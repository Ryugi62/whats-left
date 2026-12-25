# What's Left: fearless draft forecast for Cloud9 coaches

## Purpose
In a fearless series every champion played is gone for both teams. After each game a coach has minutes to answer one question: what will they pick now? What's Left recomputes the opponent's role-by-role picks from the champions that are still available, and shows how often forecasts like this were right.

## Success, in numbers
- S1. Parameters are chosen on 2025 games only. 2026 games are scored once with those parameters.
- S2. On 2026, our top 3 per role contains the real pick more often than the crossed-out frequency table, and the 95% interval of the difference (resampled by series) is above 0. If not, the README says so.
- S3. On 2026, the mean gap between stated and observed probability is below 5 points.
- S4. The browser and Python give the same probabilities (difference below 1e-9).

## Not doing
- No win probability. In our data the team with more comfort picks left won 40 of 76 game fives, which is no evidence of an edge.
- No champion art, no Riot assets, no betting use.
- No list of champions both teams want: it mostly repeats the league trend.
- No claim about scrims, player names or side selection: the data has none.

## Words
| Term | Meaning | Code |
|---|---|---|
| used | champion played earlier in this series by either team | `used` |
| available | not used (and not banned, once bans are entered) | `available` |
| chance to pick | a past game in which the champion was not used yet | exposure |
| sheet | frequency over the last 20 games, the usual spreadsheet | `sheet` |
| crossed-out sheet | sheet with used champions removed and rescaled | `crossed_out` |
| forecast | our recomputed distribution | `forecast` |

## Acceptance
- A1. Given a used champion, when forecasting, then its probability is 0 and the role still sums to 1.
- A2. Given a champion picked every time it was available but often already used, when forecasting, then it ranks above one picked equally often that was always available.
- A3. Given a team with no history, when forecasting, then the forecast equals the current league-wide rate.
- A4. Given a game, when it is forecast, then only games that started before it were read.
- A5. Given a banned champion, when bans are entered, then its probability moves to the remaining champions of that role.
- A6. Domain code imports nothing from application or adapters and does no file access.
- A7. Given the exported table, when the browser forecasts, then it matches Python.
- A8. Given a slow network, when the tables have not arrived, then the page frame, the saved theme and a line saying what is loading show at once, the line changes after 8 seconds, and the theme button works.
- A9. Given a phone with its keyboard up, when two letters are typed, then the whole list of names shows above the keyboard, on an empty board and on the example.
- A10. Given the frame is up but the program has not arrived, when the theme button is pressed, then the theme changes at once and stays; when the connection drops, then the warning with Try again shows, and pressing it after the connection returns brings the forecast.
- A11. Given names and tables both failed to load, when Try again succeeds, then the teams are listed, one is chosen, and typing finds champions.
