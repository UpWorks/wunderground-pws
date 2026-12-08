"""Offline tests for wunderground-pws: fake HTTP and fake Keychain, no network, no real key.
Run from the skill folder: python3 -m unittest discover -s tests"""
import contextlib, datetime as dt, gzip, importlib.machinery, importlib.util, io, json, os, pathlib, unittest, urllib.error
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
loader = importlib.machinery.SourceFileLoader("bw", str(ROOT / "scripts" / "wunderground-pws"))
spec = importlib.util.spec_from_loader("bw", loader)
bw = importlib.util.module_from_spec(spec); loader.exec_module(bw)

KEY = "SECRETKEY123"
CURRENT = {"observations": [{"stationID": "KTEST1", "neighborhood": "Hill", "obsTimeLocal": "2026-12-08 09:00:00",
           "humidity": 60, "winddir": 180, "uv": 2, "solarRadiation": 300, "qcStatus": 1,
           "imperial": {"temp": 55.1, "heatIndex": 55.1, "windChill": 54.0, "dewpt": 41.0, "windSpeed": 3,
                        "windGust": 7, "pressure": 30.1, "precipRate": 0, "precipTotal": 0.12}}]}
DAILY = {"summaries": [{"stationID": "KTEST1", "obsTimeLocal": "2026-12-07 23:59:00", "humidityAvg": 70,
         "imperial": {"tempLow": 40, "tempHigh": 66, "tempAvg": 52, "windgustHigh": 18, "precipTotal": 0.0}}]}


class FakeResp:
    def __init__(self, status=200, body=b"", gz=True):
        self.status = status
        self.headers = {"Content-Encoding": "gzip"} if gz and body else {}
        self._body = gzip.compress(body) if gz and body else body
    def read(self): return self._body
    def __enter__(self): return self
    def __exit__(self, *a): return False


def args(cmd, **kw):
    base = dict(cmd=cmd, station="KTEST1", units="e", account="default", json=False, start=None, end=None, hourly=False)
    base.update(kw)
    return type("A", (), base)()


class Base(unittest.TestCase):
    def setUp(self):
        os.environ.pop("WU_API_KEY", None); os.environ.pop("WU_STATION_ID", None)
        self.kc = mock.patch.object(bw, "keychain_key", return_value=KEY); self.kc.start()
        self.addCleanup(self.kc.stop)

    def run_main(self, argv, resp=None, exc=None):
        out, err = io.StringIO(), io.StringIO()
        side = exc if exc else None
        with mock.patch.object(bw.urllib.request, "urlopen", side_effect=side, return_value=resp) as uo, \
             contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = bw.main(argv)
        return code, out.getvalue(), err.getvalue(), uo


class Requests(Base):
    def test_current_path_and_params(self):
        path, params, keys, view = bw.build_request(args("current"))
        self.assertEqual(path, "/v2/pws/observations/current")
        self.assertEqual(params["stationId"], "KTEST1"); self.assertEqual(params["units"], "e")
        self.assertEqual(view, "current")

    def test_history_single_day_uses_date(self):
        path, params, _, _ = bw.build_request(args("history", start="2026-12-01"))
        self.assertEqual(path, "/v2/pws/history/daily"); self.assertEqual(params["date"], "20261201")

    def test_history_range_and_hourly(self):
        path, params, _, view = bw.build_request(args("history", start="2026-11-01", end="2026-11-30", hourly=True))
        self.assertEqual(path, "/v2/pws/history/hourly")
        self.assertEqual((params["startDate"], params["endDate"]), ("20261101", "20261130")); self.assertEqual(view, "hourly")

    def test_history_limits(self):
        for kw in (dict(start="2026-10-01", end="2026-11-15"),          # 46 days
                   dict(start="2026-11-10", end="2026-11-01"),          # end before start
                   dict(start=dt.date.today().isoformat()),             # today is not history
                   dict(start="12/01/2026")):                           # bad format
            with self.subTest(kw=kw), self.assertRaises(bw.Fatal):
                bw.build_request(args("history", **kw))

    def test_station_sources(self):
        with self.assertRaises(bw.Fatal):
            bw.station_id("bad id!")
        os.environ["WU_STATION_ID"] = "ktxenv1"
        self.assertEqual(bw.station_id(None), "KTXENV1")


class Http(Base):
    def test_current_prints_and_sends_gzip_header(self):
        code, out, err, uo = self.run_main(["current", "--station", "KTEST1"], FakeResp(body=json.dumps(CURRENT).encode()))
        self.assertEqual(code, 0)
        self.assertIn("Temp 55.1°F", out); self.assertIn("Rain today 0.12 in", out)
        req = uo.call_args[0][0]
        self.assertEqual(req.get_header("Accept-encoding"), "gzip")
        self.assertTrue(req.full_url.startswith("https://api.weather.com/v2/pws/observations/current?"))

    def test_check(self):
        code, out, _, _ = self.run_main(["check", "--station", "KTEST1"], FakeResp(body=json.dumps(CURRENT).encode()))
        self.assertEqual(code, 0); self.assertIn("ok: KTEST1", out)

    def test_daily_rows_and_json(self):
        code, out, _, _ = self.run_main(["daily", "--station", "KTEST1"], FakeResp(body=json.dumps(DAILY).encode(), gz=False))
        self.assertEqual(code, 0); self.assertIn("2026-12-07  40°F–66°F", out)
        code, out, _, _ = self.run_main(["daily", "--json", "--station", "KTEST1"], FakeResp(body=json.dumps(DAILY).encode()))
        self.assertEqual(json.loads(out)[0]["stationID"], "KTEST1")

    def test_204_is_no_data_exit_1(self):
        code, _, err, _ = self.run_main(["current", "--station", "KTEST1"], FakeResp(status=204))
        self.assertEqual(code, 1); self.assertIn("no data", err)

    def test_401_exit_2_never_leaks_key(self):
        e = urllib.error.HTTPError(f"https://api.weather.com/x?apiKey={KEY}", 401, "Unauthorized", {}, None)
        code, out, err, _ = self.run_main(["current", "--station", "KTEST1"], exc=e)
        self.assertEqual(code, 2); self.assertNotIn(KEY, out + err)

    def test_400_redacts_url(self):
        e = urllib.error.HTTPError("u", 400, "Bad", {}, None)
        code, out, err, _ = self.run_main(["current", "--station", "KTEST1"], exc=e)
        self.assertEqual(code, 2); self.assertNotIn(KEY, err); self.assertIn("apiKey=***", err)

    def test_network_error_exit_3(self):
        e = urllib.error.URLError(f"timed out for apiKey={KEY}")
        code, _, err, _ = self.run_main(["current", "--station", "KTEST1"], exc=e)
        self.assertEqual(code, 3); self.assertNotIn(KEY, err)

    def test_5xx_is_network_exit_3(self):
        e = urllib.error.HTTPError("u", 503, "Unavailable", {}, None)
        code, _, _, _ = self.run_main(["current", "--station", "KTEST1"], exc=e)
        self.assertEqual(code, 3)


FORECAST = {"dayOfWeek": ["Tuesday", "Wednesday"], "daypart": [{
    "daypartName": [None, "Tonight", "Tomorrow", "Tomorrow night"],
    "temperature": [None, 46, 67, 41], "precipChance": [None, 32, 15, 4], "qpf": [None, 0.02, 0.0, 0.0],
    "precipType": [None, "rain", "rain", "rain"], "wxPhraseLong": [None, "Showers Late", "AM Clouds/PM Sun", "Clear"],
    "windPhrase": [None, "Winds light.", "Winds light.", "Winds NW at 5 to 10 mph."],
    "thunderCategory": [None, "No thunder", "Thunder possible", "No thunder"], "narrative": [None, "a", "b", "c"]}]}


class Forecast(Base):
    def test_forecast_at_geocode_skips_null_parts(self):
        code, out, _, uo = self.run_main(["forecast", "--at", "42.3612,-71.0581"], FakeResp(body=json.dumps(FORECAST).encode()))
        self.assertEqual(code, 0)
        url = uo.call_args[0][0].full_url
        self.assertIn("/v3/wx/forecast/daily/5day", url); self.assertIn("geocode=42.36%2C-71.06", url)
        self.assertNotIn("Today", out); self.assertIn("Tonight: 46", out); self.assertIn("Thunder possible", out)

    def test_forecast_uses_station_location(self):
        obs = dict(CURRENT["observations"][0], lat=42.361, lon=-71.058)
        cur = FakeResp(body=json.dumps({"observations": [obs]}).encode()); fc = FakeResp(body=json.dumps(FORECAST).encode())
        out = io.StringIO()
        with mock.patch.object(bw.urllib.request, "urlopen", side_effect=[cur, fc]) as uo, contextlib.redirect_stdout(out):
            code = bw.main(["forecast", "--station", "KTEST1"])
        self.assertEqual(code, 0); self.assertEqual(uo.call_count, 2)
        self.assertIn("/v2/pws/observations/current", uo.call_args_list[0][0][0].full_url)

    def test_forecast_station_without_coords_exit_1(self):
        code, _, err, _ = self.run_main(["forecast", "--station", "KTEST1"], FakeResp(body=json.dumps(CURRENT).encode()))
        self.assertEqual(code, 1); self.assertIn("--at", err)

    def test_forecast_bad_inputs_exit_2(self):
        self.assertEqual(self.run_main(["forecast", "--at", "here"])[0], 2)
        self.assertEqual(self.run_main(["forecast", "--days", "9", "--at", "1,2"])[0], 2)


class Keychain(unittest.TestCase):
    def test_missing_item_is_fatal_with_add_hint(self):
        os.environ.pop("WU_API_KEY", None)
        err = bw.subprocess.CalledProcessError(44, "security")
        with mock.patch.object(bw.subprocess, "run", side_effect=err), self.assertRaises(bw.Fatal) as cm:
            bw.keychain_key("default")
        self.assertIn("add-generic-password -s wunderground-pws", str(cm.exception))

    def test_env_key_wins(self):
        os.environ["WU_API_KEY"] = KEY
        try:
            with mock.patch.object(bw.subprocess, "run") as run:
                self.assertEqual(bw.keychain_key("default"), KEY)
            run.assert_not_called()
        finally:
            os.environ.pop("WU_API_KEY", None)

    def test_key_read_from_keychain_without_argv_leak(self):
        os.environ.pop("WU_API_KEY", None)
        with mock.patch.object(bw.subprocess, "run", return_value=mock.Mock(stdout=KEY + "\n")) as run:
            self.assertEqual(bw.keychain_key("default"), KEY)
        self.assertNotIn(KEY, " ".join(run.call_args[0][0]))


if __name__ == "__main__":
    unittest.main()
