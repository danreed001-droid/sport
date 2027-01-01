# Live pace (data/pace.json)

Points still to come at each moment of a game, for the live pick lines on the pick sheet. Work in an empty folder:

    python3 pull.py nba; python3 pull.py ncaab; python3 pull.py nfl; python3 pull.py cfb     # {sport}.jsonl: score by second, line
    python3 pull_ids.py; python3 pull.py ncaab extra.csv ncaab2.jsonl                        # a season of college games
    python3 pull_players.py nba nba.jsonl 1100; python3 pull_players.py ncaab ncaab.jsonl 400; python3 pull_players.py ncaab ncaab2.jsonl 2000
    python3 fit.py nba; python3 fit.py nbap; python3 fit.py ncaab; python3 fit.py ncaabp; python3 fit.py nfl; python3 fit.py cfb

`fit.py` prints each fit tested on games it did not see ("said -> happened") and writes pace_*.json; data/pace.json is
those merged per sport with `games`, `secs` (regulation) and football's `jump` (share of scores worth 2, 3, 6, 7, 8).
