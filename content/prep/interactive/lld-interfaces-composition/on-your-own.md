An office sends out reports. Today it's a CSV file that goes into a folder. Next month other formats and other places will follow, in any mix.

`rows` is a list of lists of strings, such as `[["name", "km"], ["Asha", "12"]]`.

Write these classes:

- `Csv` and `Lines`, each with `render(rows)` that returns text:
  - `Csv` puts commas between the values and `"\n"` between the rows: `"name,km\nAsha,12"`
  - `Lines` puts `" | "` between the values: `"name | km\nAsha | 12"`
- `Folder`, with `deliver(text)`, which adds the text to its list `files`
- `Everywhere(places)`, with `deliver(text)`, which gives the text to each place in the list
- `ReportJob(format, place)`, with `run(rows)`, which renders the rows and delivers the text

Our tests bring their own formats and places too.
