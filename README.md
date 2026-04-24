<img width="3071" height="1488" alt="Screenshot 2026-04-24 110630" src="https://github.com/user-attachments/assets/b5234c5d-08b4-4b1f-af37-6ccdd58b45e7" />

# Series Episode Renamer v10

A Windows file renaming tool for TV series, anime episodes, movies, OVAs and specials.  
The app scans video files in a selected folder, searches metadata via TMDb, builds a preview, and only renames files after user confirmation.

## Key Features

- **TMDb Multi Search by default**
  - Finds both TV shows and movies.
- **TV episode renaming**
  - Supports season/episode formats such as `S01E02`, `1x02`, `Season 1 Episode 2`.
- **Anime absolute numbering**
  - Supports files like `01`, `02`, `69v2`.
  - Can automatically map absolute anime numbering to TMDb seasons.
- **Movie / OVA / Special support**
  - Supports TMDb movie entries.
  - Useful for anime specials or OVAs stored on TMDb as movies.
- **Manual TMDb link / ID loading**
  - Supports direct TV, Movie and Season links.
- **Multilingual interface**
  - German
  - English
  - French
  - Japanese
- **Metadata language selection**
  - Choose the TMDb metadata language independently from the app language.
- **Manual row correction**
  - Edit season, episode, title and target filename before renaming.
- **Backup and undo**
  - Creates a CSV backup before every rename.
  - Can restore filenames from the backup CSV.

---

## Requirements

### EXE Version

No Python installation required.

### Python Version

Requires Python and the `requests` package:

```bash
pip install requests

