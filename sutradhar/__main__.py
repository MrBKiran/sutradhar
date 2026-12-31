"""python -m sutradhar build | serve | geocode | collect"""
import argparse
import functools
import http.server
from pathlib import Path

from . import build, collect, geocode, wardmap

ROOT = Path(__file__).resolve().parent.parent


def run_build(fetch=None):
    places = geocode.Geocoder(ROOT / "data" / "geocache.json", fetch=fetch)
    folder = ROOT / "data"
    payload = build.data(build.read_works(folder), places, listed=build.count_listed(folder),
                         ward_map=wardmap.WardMap(folder / "ward_map.json"))
    build.write_js(payload, ROOT / "dashboard" / "data.js")
    (ROOT / "reports").mkdir(exist_ok=True)
    build.write_report(payload, ROOT / "reports" / "conflicts.md")
    print(payload["counts"])


def main():
    parser = argparse.ArgumentParser(prog="sutradhar")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build", help="rebuild the dashboard data and report")
    commands.add_parser("geocode", help="build, looking up new locality names online")
    serve = commands.add_parser("serve", help="show the dashboard on this computer")
    serve.add_argument("--port", type=int, default=8000)
    fetch = commands.add_parser("collect", help="download notices from the official portal")
    fetch.add_argument("district", choices=sorted(collect.DISTRICTS))
    fetch.add_argument("from_date", help="dd/mm/yyyy")
    fetch.add_argument("to_date", help="dd/mm/yyyy")
    args = parser.parse_args()
    if args.command == "build":
        run_build()
    elif args.command == "geocode":
        run_build(fetch=geocode.nominatim)
    elif args.command == "serve":
        handler = functools.partial(http.server.SimpleHTTPRequestHandler,
                                    directory=str(ROOT / "dashboard"))
        print(f"Open http://localhost:{args.port}")
        http.server.ThreadingHTTPServer(("127.0.0.1", args.port), handler).serve_forever()
    else:
        rows = collect.tender_list(collect.DISTRICTS[args.district], args.from_date, args.to_date)
        collect.download(rows, ROOT / "data" / "notices" / args.district)
        print(f"{len(rows)} notices")


if __name__ == "__main__":
    main()
