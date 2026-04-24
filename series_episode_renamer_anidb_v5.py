import os
import re
import csv
import json
import time
import gzip
import threading
import tkinter as tk
import xml.etree.ElementTree as ET
from tkinter import ttk, filedialog, messagebox
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Dict, List, Tuple, Any

try:
    import requests
except ImportError:
    requests = None


APP_TITLE = "Series Episode Renamer – TMDb / AniList / AniDB v5"
CONFIG_FILE = Path.home() / ".series_episode_renamer_config.json"
CACHE_DIR = Path.home() / ".series_episode_renamer_cache"

VIDEO_EXTENSIONS = {
    ".mkv", ".mp4", ".avi", ".mov", ".wmv", ".m4v", ".ts", ".flv", ".webm"
}

LANGUAGES = {
    "Deutsch (de-DE)": "de-DE",
    "Englisch (en-US)": "en-US",
    "Japanisch (ja-JP)": "ja-JP",
    "Französisch (fr-FR)": "fr-FR",
    "Luxemburgisch (lb-LU)": "lb-LU",
    "Italienisch (it-IT)": "it-IT",
    "Spanisch (es-ES)": "es-ES",
    "Portugiesisch (pt-PT)": "pt-PT",
}

ANIDB_LANG_FALLBACKS = {
    "de-DE": ["de", "en", "x-jat", "ja"],
    "en-US": ["en", "x-jat", "ja", "de", "fr"],
    "ja-JP": ["ja", "x-jat", "en", "de", "fr"],
    "fr-FR": ["fr", "en", "x-jat", "ja"],
    "lb-LU": ["de", "en", "fr", "x-jat", "ja"],
    "it-IT": ["it", "en", "x-jat", "ja"],
    "es-ES": ["es", "en", "x-jat", "ja"],
    "pt-PT": ["pt", "en", "x-jat", "ja"],
}

DATA_SOURCES = [
    "TMDb",
    "AniList Suche + TMDb Episoden",
    "AniDB Suche + AniDB Episoden",
]


@dataclass
class MediaFile:
    path: Path
    season: Optional[int]
    episode: Optional[int]
    current_name: str
    proposed_name: str = ""
    episode_title: str = ""
    status: str = ""
    detected_absolute_episode: Optional[int] = None


@dataclass
class SearchResult:
    provider: str
    id: str
    name: str
    original_name: str
    first_air_date: str
    overview: str
    tmdb_id: Optional[int] = None
    anilist_id: Optional[int] = None
    anidb_aid: Optional[int] = None
    episode_count: Optional[int] = None


class TmdbClient:
    BASE_URL = "https://api.themoviedb.org/3"

    def __init__(self, token_or_key: str, language: str = "de-DE"):
        self.token_or_key = token_or_key.strip()
        self.language = language.strip() or "de-DE"

    def _uses_bearer_token(self) -> bool:
        return self.token_or_key.startswith("ey") or len(self.token_or_key) > 60

    def _headers(self) -> Dict[str, str]:
        if self._uses_bearer_token():
            return {
                "Authorization": f"Bearer {self.token_or_key}",
                "Accept": "application/json",
            }
        return {"Accept": "application/json"}

    def _params(self, extra: Optional[dict] = None, language: Optional[str] = None) -> dict:
        params = {"language": language or self.language}
        if not self._uses_bearer_token():
            params["api_key"] = self.token_or_key
        if extra:
            params.update(extra)
        return params

    def get(self, endpoint: str, params: Optional[dict] = None, language: Optional[str] = None) -> dict:
        if requests is None:
            raise RuntimeError("Das Python-Paket 'requests' ist nicht installiert. Bitte ausführen: pip install requests")

        if not self.token_or_key:
            raise RuntimeError("Bitte einen TMDb API Key oder Read Access Token eintragen.")

        response = requests.get(
            self.BASE_URL + endpoint,
            headers=self._headers(),
            params=self._params(params, language=language),
            timeout=20,
        )

        if response.status_code == 401:
            raise RuntimeError("TMDb API-Key/Token ist ungültig oder fehlt.")
        if response.status_code == 404:
            raise RuntimeError("TMDb-Datensatz nicht gefunden.")
        if not response.ok:
            raise RuntimeError(f"TMDb Fehler {response.status_code}: {response.text[:300]}")

        return response.json()

    def search_tv(self, query: str, year: str = "") -> List[SearchResult]:
        params = {"query": query, "include_adult": "false"}
        if year.strip().isdigit():
            params["first_air_date_year"] = year.strip()

        data = self.get("/search/tv", params)
        results: List[SearchResult] = []

        for item in data.get("results", [])[:20]:
            tmdb_id = int(item.get("id"))
            results.append(SearchResult(
                provider="TMDb",
                id=str(tmdb_id),
                name=item.get("name") or "",
                original_name=item.get("original_name") or "",
                first_air_date=item.get("first_air_date") or "",
                overview=item.get("overview") or "",
                tmdb_id=tmdb_id,
            ))

        return results

    def get_tv_details(self, show_id: int) -> dict:
        return self.get(f"/tv/{show_id}")

    def get_regular_seasons(self, show_id: int) -> List[int]:
        data = self.get_tv_details(show_id)
        seasons: List[int] = []

        for season in data.get("seasons", []):
            number = season.get("season_number")
            episode_count = season.get("episode_count") or 0

            if number is not None and int(number) > 0 and int(episode_count) > 0:
                seasons.append(int(number))

        return sorted(seasons)

    def get_season_episodes(self, show_id: int, season_number: int) -> Dict[int, str]:
        data = self.get(f"/tv/{show_id}/season/{season_number}")
        episodes = self._extract_episode_titles(data)

        if any(not title for title in episodes.values()):
            fallback_data = self.get(f"/tv/{show_id}/season/{season_number}", language="en-US")
            fallback_episodes = self._extract_episode_titles(fallback_data)

            for ep_num, fallback_title in fallback_episodes.items():
                if not episodes.get(ep_num) and fallback_title:
                    episodes[ep_num] = fallback_title

        return episodes

    @staticmethod
    def _extract_episode_titles(data: dict) -> Dict[int, str]:
        episodes: Dict[int, str] = {}

        for ep in data.get("episodes", []):
            number = ep.get("episode_number")
            name = ep.get("name") or ""

            if number is not None:
                episodes[int(number)] = name.strip()

        return episodes


class AniListClient:
    GRAPHQL_URL = "https://graphql.anilist.co"

    def search_anime(self, query: str) -> List[SearchResult]:
        if requests is None:
            raise RuntimeError("Das Python-Paket 'requests' ist nicht installiert. Bitte ausführen: pip install requests")

        gql = """
        query ($search: String) {
          Page(page: 1, perPage: 20) {
            media(search: $search, type: ANIME, sort: SEARCH_MATCH) {
              id
              title {
                romaji
                english
                native
              }
              startDate {
                year
                month
                day
              }
              episodes
              description(asHtml: false)
              siteUrl
            }
          }
        }
        """

        response = requests.post(
            self.GRAPHQL_URL,
            json={"query": gql, "variables": {"search": query}},
            timeout=20,
        )

        if not response.ok:
            raise RuntimeError(f"AniList Fehler {response.status_code}: {response.text[:300]}")

        data = response.json()
        media = data.get("data", {}).get("Page", {}).get("media", [])
        results: List[SearchResult] = []

        for item in media:
            title = item.get("title") or {}
            name = title.get("english") or title.get("romaji") or title.get("native") or ""
            original = title.get("romaji") or title.get("native") or name

            start_date = item.get("startDate") or {}
            year = start_date.get("year")
            first_air_date = str(year) if year else ""

            overview = item.get("description") or ""
            overview = re.sub(r"<[^>]+>", "", overview).strip()

            results.append(SearchResult(
                provider="AniList",
                id=str(item.get("id")),
                name=name,
                original_name=original,
                first_air_date=first_air_date,
                overview=overview,
                anilist_id=int(item.get("id")),
                episode_count=item.get("episodes"),
            ))

        return results


class AniDBClient:
    """
    AniDB HTTP API integration.

    Important:
    - Use your own registered AniDB client name/version if possible.
    - Uses local caching because AniDB is strict about repeated HTTP requests.
    - Sleeps between HTTP anime requests.
    """

    TITLES_URL = "https://anidb.net/api/anime-titles.xml.gz"
    HTTP_API_URL = "http://api.anidb.net:9001/httpapi"
    TITLES_CACHE = CACHE_DIR / "anidb_anime_titles.xml.gz"
    EPISODE_CACHE_DIR = CACHE_DIR / "anidb_episodes"

    def __init__(self, client_name: str, client_version: str, language_code: str):
        self.client_name = sanitize_anidb_client_name(client_name.strip() or "seriesrenamer")
        self.client_version = sanitize_anidb_client_version(client_version.strip() or "1")
        self.language_code = language_code
        CACHE_DIR.mkdir(exist_ok=True)
        self.EPISODE_CACHE_DIR.mkdir(exist_ok=True)

    def search_anime(self, query: str, max_results: int = 30) -> List[SearchResult]:
        titles = self.load_title_index()
        normalized_query = normalize_search(query)

        scored: Dict[int, Dict[str, Any]] = {}

        for entry in titles:
            aid = entry["aid"]
            title = entry["title"]
            normalized_title = normalize_search(title)

            score = 0
            if normalized_title == normalized_query:
                score = 1000
            elif normalized_title.startswith(normalized_query):
                score = 700
            elif normalized_query in normalized_title:
                score = 500
            else:
                query_parts = [p for p in normalized_query.split() if len(p) > 1]
                if query_parts and all(p in normalized_title for p in query_parts):
                    score = 300 + len(query_parts)
                elif query_parts and any(p in normalized_title for p in query_parts):
                    score = 100

            # Prefer official/main titles slightly.
            if entry.get("type") == "official":
                score += 40
            elif entry.get("type") == "main":
                score += 60
            elif entry.get("type") == "synonym":
                score += 10

            if score <= 0:
                continue

            if aid not in scored or score > scored[aid]["score"]:
                scored[aid] = {
                    "score": score,
                    "title": title,
                    "lang": entry.get("lang", ""),
                    "type": entry.get("type", ""),
                }

        sorted_items = sorted(scored.items(), key=lambda kv: kv[1]["score"], reverse=True)[:max_results]

        results: List[SearchResult] = []
        for aid, item in sorted_items:
            results.append(SearchResult(
                provider="AniDB",
                id=str(aid),
                name=item["title"],
                original_name=f'{item.get("type", "")} / {item.get("lang", "")}'.strip(" /"),
                first_air_date="",
                overview="",
                anidb_aid=int(aid),
            ))

        return results

    def load_title_index(self) -> List[Dict[str, Any]]:
        if not self.TITLES_CACHE.exists() or self._cache_too_old(self.TITLES_CACHE, max_age_days=14):
            self.download_title_index()

        try:
            with gzip.open(self.TITLES_CACHE, "rb") as f:
                xml_bytes = f.read()
        except OSError:
            # Falls AniDB irgendwann unkomprimiert oder fehlerhaft im Cache liegt.
            xml_bytes = self.TITLES_CACHE.read_bytes()

        root = ET.fromstring(xml_bytes)
        entries: List[Dict[str, Any]] = []

        for anime in root.findall("anime"):
            aid_text = anime.attrib.get("aid", "")
            if not aid_text.isdigit():
                continue
            aid = int(aid_text)

            for title in anime.findall("title"):
                value = (title.text or "").strip()
                if not value:
                    continue

                entries.append({
                    "aid": aid,
                    "title": value,
                    "type": title.attrib.get("type", ""),
                    "lang": title.attrib.get("{http://www.w3.org/XML/1998/namespace}lang", title.attrib.get("xml:lang", "")),
                })

        return entries

    def download_title_index(self):
        if requests is None:
            raise RuntimeError("Das Python-Paket 'requests' ist nicht installiert. Bitte ausführen: pip install requests")

        response = requests.get(self.TITLES_URL, timeout=45)
        if not response.ok:
            raise RuntimeError(f"AniDB Titelliste konnte nicht geladen werden: HTTP {response.status_code}")

        self.TITLES_CACHE.write_bytes(response.content)

    @staticmethod
    def _cache_too_old(path: Path, max_age_days: int) -> bool:
        if not path.exists():
            return True
        age_seconds = time.time() - path.stat().st_mtime
        return age_seconds > (max_age_days * 24 * 60 * 60)

    def get_episode_titles(self, aid: int) -> Dict[int, str]:
        cache_file = self.EPISODE_CACHE_DIR / f"aid_{aid}_{self.language_code}.json"

        if cache_file.exists() and not self._cache_too_old(cache_file, max_age_days=30):
            try:
                data = json.loads(cache_file.read_text(encoding="utf-8"))
                return {int(k): v for k, v in data.items()}
            except Exception:
                pass

        xml_root = self.fetch_anime_xml(aid)
        episodes = self.extract_normal_episode_titles(xml_root)
        cache_file.write_text(json.dumps(episodes, ensure_ascii=False, indent=2), encoding="utf-8")
        return episodes

    def fetch_anime_xml(self, aid: int) -> ET.Element:
        if requests is None:
            raise RuntimeError("Das Python-Paket 'requests' ist nicht installiert. Bitte ausführen: pip install requests")

        # AniDB-friendly delay. With cache, this only happens on first fetch per anime/language.
        time.sleep(2.2)

        params = {
            "request": "anime",
            "client": self.client_name,
            "clientver": self.client_version,
            "protover": "1",
            "aid": str(aid),
        }

        response = requests.get(self.HTTP_API_URL, params=params, timeout=30)

        if response.status_code in {403, 429, 503}:
            raise RuntimeError(
                f"AniDB hat die Anfrage abgelehnt oder rate-limited: HTTP {response.status_code}.\n"
                "Bitte später erneut versuchen und einen registrierten AniDB-Clientnamen verwenden."
            )

        if not response.ok:
            raise RuntimeError(f"AniDB HTTP Fehler {response.status_code}: {response.text[:300]}")

        text_start = response.text[:300].lower()
        if "<error" in text_start or "banned" in text_start:
            raise RuntimeError(f"AniDB meldet einen Fehler: {response.text[:500]}")

        return ET.fromstring(response.content)

    def extract_normal_episode_titles(self, root: ET.Element) -> Dict[int, str]:
        episodes: Dict[int, str] = {}

        for ep in root.findall(".//episode"):
            epno_el = ep.find("epno")
            if epno_el is None:
                continue

            ep_type = epno_el.attrib.get("type", "1")
            epno_text = (epno_el.text or "").strip()

            # AniDB type 1 = normal episode. Specials, credits, trailers etc. are ignored.
            if ep_type != "1":
                continue

            if not epno_text.isdigit():
                continue

            ep_num = int(epno_text)
            title = self.pick_episode_title(ep)

            if title:
                episodes[ep_num] = title

        return episodes

    def pick_episode_title(self, ep: ET.Element) -> str:
        titles_by_lang: Dict[str, str] = {}

        for title_el in ep.findall("title"):
            text = (title_el.text or "").strip()
            if not text:
                continue

            lang = title_el.attrib.get("{http://www.w3.org/XML/1998/namespace}lang", title_el.attrib.get("xml:lang", "")).strip()
            if lang and lang not in titles_by_lang:
                titles_by_lang[lang] = text

        fallback_langs = ANIDB_LANG_FALLBACKS.get(self.language_code, ["en", "x-jat", "ja", "de", "fr"])

        for lang in fallback_langs:
            if titles_by_lang.get(lang):
                return titles_by_lang[lang]

        if titles_by_lang:
            return next(iter(titles_by_lang.values()))

        return ""


class EditRowDialog(tk.Toplevel):
    def __init__(self, parent, media_file: MediaFile, default_new_name: str):
        super().__init__(parent)
        self.title("Zeile manuell korrigieren")
        self.resizable(False, False)
        self.result = None

        self.season_var = tk.StringVar(value="" if media_file.season is None else str(media_file.season))
        self.episode_var = tk.StringVar(value="" if media_file.episode is None else str(media_file.episode))
        self.title_var = tk.StringVar(value=media_file.episode_title)
        self.new_name_var = tk.StringVar(value=media_file.proposed_name or default_new_name)
        self.status_ok_var = tk.BooleanVar(value=True)

        frame = ttk.Frame(self, padding=12)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Aktueller Dateiname:").grid(row=0, column=0, sticky="w")
        ttk.Label(frame, text=media_file.current_name, width=90).grid(row=0, column=1, sticky="w", padx=8)

        ttk.Label(frame, text="Season:").grid(row=1, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(frame, textvariable=self.season_var, width=10).grid(row=1, column=1, sticky="w", padx=8, pady=(8, 0))

        ttk.Label(frame, text="Episode:").grid(row=2, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(frame, textvariable=self.episode_var, width=10).grid(row=2, column=1, sticky="w", padx=8, pady=(8, 0))

        ttk.Label(frame, text="Folgentitel:").grid(row=3, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(frame, textvariable=self.title_var, width=95).grid(row=3, column=1, sticky="ew", padx=8, pady=(8, 0))

        ttk.Label(frame, text="Neuer Dateiname:").grid(row=4, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(frame, textvariable=self.new_name_var, width=95).grid(row=4, column=1, sticky="ew", padx=8, pady=(8, 0))

        ttk.Checkbutton(frame, text="Status auf OK setzen", variable=self.status_ok_var).grid(
            row=5, column=1, sticky="w", padx=8, pady=(8, 0)
        )

        buttons = ttk.Frame(frame)
        buttons.grid(row=6, column=0, columnspan=2, sticky="e", pady=(14, 0))

        ttk.Button(buttons, text="Abbrechen", command=self.cancel).pack(side="right")
        ttk.Button(buttons, text="Übernehmen", command=self.ok).pack(side="right", padx=(0, 8))

        self.bind("<Escape>", lambda _e: self.cancel())
        self.bind("<Return>", lambda _e: self.ok())

        self.transient(parent)
        self.grab_set()
        self.wait_visibility()
        self.focus()

    def ok(self):
        try:
            season = int(self.season_var.get().strip()) if self.season_var.get().strip() else None
            episode = int(self.episode_var.get().strip()) if self.episode_var.get().strip() else None
        except ValueError:
            messagebox.showerror("Fehler", "Season und Episode müssen Zahlen sein oder leer bleiben.", parent=self)
            return

        title = self.title_var.get().strip()
        new_name = self.new_name_var.get().strip()

        if not new_name:
            messagebox.showerror("Fehler", "Neuer Dateiname darf nicht leer sein.", parent=self)
            return

        self.result = {
            "season": season,
            "episode": episode,
            "title": title,
            "new_name": new_name,
            "status_ok": self.status_ok_var.get(),
        }
        self.destroy()

    def cancel(self):
        self.result = None
        self.destroy()


class SeriesRenamerApp(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title(APP_TITLE)
        self.geometry("1580x900")
        self.minsize(1280, 760)

        self.folder_var = tk.StringVar()
        self.series_var = tk.StringVar()
        self.year_var = tk.StringVar()
        self.season_override_var = tk.StringVar()
        self.api_var = tk.StringVar()
        self.anidb_client_var = tk.StringVar(value="seriesrenamer")
        self.anidb_clientver_var = tk.StringVar(value="1")
        self.format_var = tk.StringVar(value="{series} - E{abs_episode:03d} - {title}{ext}")

        self.language_label_var = tk.StringVar(value="Deutsch (de-DE)")
        self.data_source_var = tk.StringVar(value="TMDb")

        self.recursive_var = tk.BooleanVar(value=False)
        self.use_folder_as_title_var = tk.BooleanVar(value=True)
        self.absolute_numbering_var = tk.BooleanVar(value=True)

        self.selected_result: Optional[SearchResult] = None
        self.media_files: List[MediaFile] = []
        self.result_map: Dict[str, SearchResult] = {}

        self.load_config()
        self.build_ui()

    def current_language_code(self) -> str:
        return LANGUAGES.get(self.language_label_var.get(), "de-DE")

    def load_config(self):
        if not CONFIG_FILE.exists():
            return

        try:
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))

            self.api_var.set(data.get("tmdb_api", data.get("api", "")))
            self.anidb_client_var.set(data.get("anidb_client", "seriesrenamer"))
            self.anidb_clientver_var.set(data.get("anidb_clientver", "1"))

            language_code = data.get("language", "de-DE")
            label = next((name for name, code in LANGUAGES.items() if code == language_code), "Deutsch (de-DE)")
            self.language_label_var.set(label)

            self.format_var.set(data.get("format", "{series} - E{abs_episode:03d} - {title}{ext}"))
            self.absolute_numbering_var.set(bool(data.get("absolute_numbering", True)))
            self.data_source_var.set(data.get("data_source", "TMDb"))
        except Exception:
            pass

    def save_config(self):
        data = {
            "tmdb_api": self.api_var.get().strip(),
            "anidb_client": self.anidb_client_var.get().strip(),
            "anidb_clientver": self.anidb_clientver_var.get().strip(),
            "language": self.current_language_code(),
            "format": self.format_var.get().strip(),
            "absolute_numbering": self.absolute_numbering_var.get(),
            "data_source": self.data_source_var.get(),
        }

        try:
            CONFIG_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
            self.status_var.set("Config gespeichert.")
        except Exception as exc:
            messagebox.showerror("Fehler", f"Config konnte nicht gespeichert werden:\n{exc}")

    def build_ui(self):
        root = ttk.Frame(self, padding=10)
        root.pack(fill="both", expand=True)

        top = ttk.LabelFrame(root, text="1. Ordner, Serie und Quellen", padding=10)
        top.pack(fill="x")

        ttk.Label(top, text="Ordner:").grid(row=0, column=0, sticky="w")
        ttk.Entry(top, textvariable=self.folder_var).grid(row=0, column=1, sticky="ew", padx=6)
        ttk.Button(top, text="Auswählen", command=self.choose_folder).grid(row=0, column=2)
        ttk.Checkbutton(top, text="Unterordner scannen", variable=self.recursive_var).grid(row=0, column=3, padx=8, sticky="w")

        ttk.Label(top, text="Serientitel:").grid(row=1, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(top, textvariable=self.series_var).grid(row=1, column=1, sticky="ew", padx=6, pady=(8, 0))
        ttk.Button(top, text="Suchen", command=self.search_threaded).grid(row=1, column=2, pady=(8, 0))
        ttk.Checkbutton(top, text="Titel aus Ordner übernehmen", variable=self.use_folder_as_title_var).grid(row=1, column=3, padx=8, pady=(8, 0), sticky="w")

        ttk.Label(top, text="Quelle:").grid(row=2, column=0, sticky="w", pady=(8, 0))
        source_box = ttk.Combobox(top, textvariable=self.data_source_var, values=DATA_SOURCES, width=34, state="readonly")
        source_box.grid(row=2, column=1, sticky="w", padx=6, pady=(8, 0))

        ttk.Label(top, text="Jahr optional:").grid(row=2, column=1, sticky="w", padx=(300, 0), pady=(8, 0))
        ttk.Entry(top, textvariable=self.year_var, width=10).grid(row=2, column=1, sticky="w", padx=(395, 0), pady=(8, 0))

        ttk.Label(top, text="Sprache:").grid(row=2, column=1, sticky="w", padx=(490, 0), pady=(8, 0))
        lang_box = ttk.Combobox(top, textvariable=self.language_label_var, values=list(LANGUAGES.keys()), width=22, state="readonly")
        lang_box.grid(row=2, column=1, sticky="w", padx=(555, 0), pady=(8, 0))

        ttk.Label(top, text="Season erzwingen optional:").grid(row=2, column=2, sticky="e", pady=(8, 0))
        ttk.Entry(top, textvariable=self.season_override_var, width=8).grid(row=2, column=3, sticky="w", padx=8, pady=(8, 0))

        ttk.Label(top, text="TMDb API Key oder Read Access Token:").grid(row=3, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(top, textvariable=self.api_var, show="*").grid(row=3, column=1, sticky="ew", padx=6, pady=(8, 0))
        ttk.Button(top, text="Dateien scannen", command=self.scan_folder).grid(row=3, column=2, pady=(8, 0))
        ttk.Button(top, text="Config speichern", command=self.save_config).grid(row=3, column=3, sticky="w", pady=(8, 0))

        ttk.Label(top, text="AniDB Client:").grid(row=4, column=0, sticky="w", pady=(8, 0))
        anidb_frame = ttk.Frame(top)
        anidb_frame.grid(row=4, column=1, sticky="w", padx=6, pady=(8, 0))
        ttk.Entry(anidb_frame, textvariable=self.anidb_client_var, width=24).pack(side="left")
        ttk.Label(anidb_frame, text="Version:").pack(side="left", padx=(12, 4))
        ttk.Entry(anidb_frame, textvariable=self.anidb_clientver_var, width=6).pack(side="left")

        ttk.Label(top, text="Rename-Format:").grid(row=5, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(top, textvariable=self.format_var).grid(row=5, column=1, columnspan=3, sticky="ew", padx=6, pady=(8, 0))

        ttk.Checkbutton(
            top,
            text="Anime/absolute Nummerierung automatisch auf TMDb-Seasons mappen",
            variable=self.absolute_numbering_var,
        ).grid(row=6, column=1, columnspan=3, sticky="w", padx=6, pady=(8, 0))

        ttk.Label(
            top,
            text="Hinweis: Bei AniDB werden normale Episoden als E001/E002... behandelt; Specials werden ignoriert.",
        ).grid(row=7, column=1, columnspan=3, sticky="w", padx=6, pady=(4, 0))

        top.columnconfigure(1, weight=1)

        middle = ttk.PanedWindow(root, orient="horizontal")
        middle.pack(fill="both", expand=True, pady=10)

        shows_frame = ttk.LabelFrame(middle, text="2. Suchresultate", padding=8)
        middle.add(shows_frame, weight=1)

        self.results_tree = ttk.Treeview(
            shows_frame,
            columns=("provider", "id", "name", "year", "episodes", "original"),
            show="headings",
            height=10,
        )
        self.results_tree.heading("provider", text="Quelle")
        self.results_tree.heading("id", text="ID")
        self.results_tree.heading("name", text="Name")
        self.results_tree.heading("year", text="Jahr")
        self.results_tree.heading("episodes", text="Folgen")
        self.results_tree.heading("original", text="Original/Info")

        self.results_tree.column("provider", width=75, anchor="center")
        self.results_tree.column("id", width=80, anchor="center")
        self.results_tree.column("name", width=240)
        self.results_tree.column("year", width=60, anchor="center")
        self.results_tree.column("episodes", width=60, anchor="center")
        self.results_tree.column("original", width=230)

        self.results_tree.pack(fill="both", expand=True)
        self.results_tree.bind("<<TreeviewSelect>>", self.on_result_select)

        files_frame = ttk.LabelFrame(middle, text="3. Vorschau vor dem Umbenennen", padding=8)
        middle.add(files_frame, weight=3)

        columns = ("old", "detected", "season", "episode", "title", "new", "status")
        self.files_tree = ttk.Treeview(files_frame, columns=columns, show="headings", selectmode="extended")

        for col, text, width in [
            ("old", "Aktueller Dateiname", 290),
            ("detected", "Erkannt", 90),
            ("season", "S", 45),
            ("episode", "E", 45),
            ("title", "Folgentitel", 260),
            ("new", "Neuer Dateiname", 450),
            ("status", "Status", 190),
        ]:
            self.files_tree.heading(col, text=text)
            self.files_tree.column(col, width=width, anchor="w")

        self.files_tree.pack(fill="both", expand=True)
        self.files_tree.bind("<Double-1>", lambda _e: self.edit_selected_row())

        bottom = ttk.Frame(root)
        bottom.pack(fill="x")

        ttk.Button(bottom, text="Folgentitel laden + Vorschau erstellen", command=self.build_preview_threaded).pack(side="left")
        ttk.Button(bottom, text="Ausgewählte Zeile bearbeiten", command=self.edit_selected_row).pack(side="left", padx=(8, 0))
        ttk.Button(bottom, text="Ausgewählte umbenennen", command=lambda: self.rename_files(selected_only=True)).pack(side="left", padx=(8, 0))
        ttk.Button(bottom, text="Alle gültigen umbenennen", command=lambda: self.rename_files(selected_only=False)).pack(side="left", padx=(8, 0))
        ttk.Button(bottom, text="Rename rückgängig...", command=self.undo_from_backup_csv).pack(side="left", padx=(8, 0))
        ttk.Button(bottom, text="Backup-CSV öffnen", command=self.open_backup_folder).pack(side="left", padx=(8, 0))

        self.status_var = tk.StringVar(value="Bereit.")
        ttk.Label(bottom, textvariable=self.status_var).pack(side="right")

    def choose_folder(self):
        folder = filedialog.askdirectory(title="Ordner mit Serienfolgen auswählen")
        if not folder:
            return

        self.folder_var.set(folder)

        if self.use_folder_as_title_var.get():
            self.series_var.set(Path(folder).name.replace(".", " ").replace("_", " ").strip())

    def scan_folder(self):
        folder = Path(self.folder_var.get().strip())

        if not folder.exists() or not folder.is_dir():
            messagebox.showerror("Fehler", "Bitte einen gültigen Ordner auswählen.")
            return

        self.media_files.clear()
        pattern_files = folder.rglob("*") if self.recursive_var.get() else folder.iterdir()

        for p in pattern_files:
            if p.is_file() and p.suffix.lower() in VIDEO_EXTENSIONS:
                season, episode = parse_season_episode(p.name)
                detected_absolute = episode if season is None and episode is not None else None

                if self.season_override_var.get().strip().isdigit():
                    season = int(self.season_override_var.get().strip())
                    detected_absolute = None

                self.media_files.append(MediaFile(
                    path=p,
                    season=season,
                    episode=episode,
                    current_name=p.name,
                    detected_absolute_episode=detected_absolute,
                ))

        self.media_files.sort(key=lambda m: (
            m.detected_absolute_episode if m.detected_absolute_episode is not None else 999999,
            m.season if m.season is not None else 999999,
            m.episode if m.episode is not None else 999999,
            natural_key(m.current_name),
        ))

        self.refresh_files_tree()
        self.status_var.set(f"{len(self.media_files)} Videodateien gefunden.")

    def search_threaded(self):
        threading.Thread(target=self.search, daemon=True).start()

    def search(self):
        try:
            query = self.series_var.get().strip()
            if not query:
                raise RuntimeError("Bitte Serientitel eingeben.")

            source = self.data_source_var.get()
            self.set_status(f"Suche über {source}...")

            if source == "TMDb":
                client = TmdbClient(self.api_var.get(), self.current_language_code())
                results = client.search_tv(query, self.year_var.get())

            elif source == "AniList Suche + TMDb Episoden":
                results = AniListClient().search_anime(query)

            elif source == "AniDB Suche + AniDB Episoden":
                client = AniDBClient(
                    self.anidb_client_var.get(),
                    self.anidb_clientver_var.get(),
                    self.current_language_code(),
                )
                results = client.search_anime(query)

            else:
                raise RuntimeError(f"Unbekannte Quelle: {source}")

            self.after(0, lambda: self.fill_results(results))
            self.set_status(f"{len(results)} Resultate gefunden.")

        except Exception as exc:
            self.show_error(str(exc))

    def fill_results(self, results: List[SearchResult]):
        for row in self.results_tree.get_children():
            self.results_tree.delete(row)

        self.result_map = {}

        for idx, result in enumerate(results):
            iid = str(idx)
            self.result_map[iid] = result
            year = result.first_air_date[:4] if result.first_air_date else ""
            episodes = "" if result.episode_count is None else str(result.episode_count)

            self.results_tree.insert(
                "",
                "end",
                iid=iid,
                values=(result.provider, result.id, result.name, year, episodes, result.original_name),
            )

        if results:
            first = "0"
            self.results_tree.selection_set(first)
            self.results_tree.focus(first)
            self.selected_result = results[0]

    def on_result_select(self, _event=None):
        selected = self.results_tree.selection()

        if selected:
            self.selected_result = self.result_map.get(selected[0])

            if self.selected_result:
                self.series_var.set(self.selected_result.name)

    def build_preview_threaded(self):
        threading.Thread(target=self.build_preview, daemon=True).start()

    def build_preview(self):
        try:
            if not self.selected_result:
                raise RuntimeError("Bitte zuerst eine Serie aus den Suchresultaten auswählen.")

            if not self.media_files:
                self.scan_folder()
                if not self.media_files:
                    raise RuntimeError("Keine Videodateien gefunden.")

            if self.selected_result.provider == "AniDB":
                self.build_preview_anidb()
            elif self.selected_result.provider == "TMDb":
                self.build_preview_tmdb()
            else:
                raise RuntimeError(
                    "AniList ist als Such-/Titelhilfe eingebaut, liefert hier aber keine Episodentitel.\n\n"
                    "Bitte danach entweder einen TMDb- oder AniDB-Treffer auswählen."
                )

        except Exception as exc:
            self.show_error(str(exc))

    def build_preview_anidb(self):
        aid = self.selected_result.anidb_aid
        if aid is None:
            raise RuntimeError("Kein AniDB-AID ausgewählt.")

        self.set_status("Lade AniDB-Episodentitel...")

        client = AniDBClient(
            self.anidb_client_var.get(),
            self.anidb_clientver_var.get(),
            self.current_language_code(),
        )
        episode_titles = client.get_episode_titles(aid)

        existing_new_names = set()

        for m in self.media_files:
            # AniDB nutzt hier normale absolute Anime-Episoden: 1,2,3...
            abs_ep = m.detected_absolute_episode or m.episode

            if abs_ep is None:
                m.status = "Episode nicht erkannt"
                m.proposed_name = ""
                m.episode_title = ""
                continue

            title = episode_titles.get(abs_ep, "")

            if not title:
                m.status = "AniDB-Titel nicht gefunden"
                m.proposed_name = ""
                m.episode_title = ""
                continue

            m.episode_title = title
            m.detected_absolute_episode = abs_ep

            # Für AniDB setzen wir Season standardmäßig leer/1 nur für Format-Kompatibilität.
            # Empfohlenes Format für AniDB: {series} - E{abs_episode:03d} - {title}{ext}
            if m.season is None:
                m.season = 1
            m.episode = abs_ep

            try:
                new_name = self.make_new_name(m)
            except Exception as exc:
                m.status = f"Formatfehler: {exc}"
                m.proposed_name = ""
                continue

            if new_name in existing_new_names:
                m.status = "Doppelter Zielname"
            elif (m.path.parent / new_name).exists() and new_name != m.current_name:
                m.status = "Zieldatei existiert bereits"
            else:
                m.status = "OK"

            existing_new_names.add(new_name)
            m.proposed_name = new_name

        self.after(0, self.refresh_files_tree)
        self.set_status("AniDB-Vorschau erstellt. Bitte prüfen, dann Rename bestätigen.")

    def build_preview_tmdb(self):
        self.set_status("Lade TMDb-Folgentitel...")

        client = TmdbClient(self.api_var.get(), self.current_language_code())
        tmdb_id = self.selected_result.tmdb_id

        if tmdb_id is None:
            raise RuntimeError("Kein TMDb-Treffer ausgewählt.")

        has_absolute_numbering = (
            self.absolute_numbering_var.get()
            and any(m.season is None and m.episode is not None for m in self.media_files)
        )

        explicit_seasons = {
            m.season for m in self.media_files
            if m.season is not None
        }

        if has_absolute_numbering:
            seasons = client.get_regular_seasons(tmdb_id)
        else:
            seasons = sorted(explicit_seasons)

        if not seasons:
            raise RuntimeError(
                "Keine Season erkannt. Bei Anime/absoluter Nummerierung Season-Feld leer lassen "
                "und die Option für absolute Nummerierung aktivieren."
            )

        title_cache: Dict[Tuple[int, int], str] = {}
        absolute_cache: Dict[int, Tuple[int, int, str]] = {}
        absolute_counter = 1

        for season in seasons:
            episodes = client.get_season_episodes(tmdb_id, season)

            for ep_num in sorted(episodes.keys()):
                title = episodes.get(ep_num, "")
                title_cache[(season, ep_num)] = title
                absolute_cache[absolute_counter] = (season, ep_num, title)
                absolute_counter += 1

            time.sleep(0.15)

        existing_new_names = set()

        for m in self.media_files:
            title = ""

            if has_absolute_numbering and m.season is None and m.episode is not None:
                absolute_episode = m.detected_absolute_episode or m.episode
                mapped = absolute_cache.get(absolute_episode)

                if mapped:
                    mapped_season, mapped_episode, title = mapped
                    m.season = mapped_season
                    m.episode = mapped_episode
                else:
                    title = ""

            elif m.season is not None and m.episode is not None:
                title = title_cache.get((m.season, m.episode), "")

            else:
                m.status = "S/E nicht erkannt"
                m.proposed_name = ""
                m.episode_title = ""
                continue

            if not title:
                m.status = "Folgentitel nicht gefunden"
                m.proposed_name = ""
                m.episode_title = ""
                continue

            m.episode_title = title

            try:
                new_name = self.make_new_name(m)
            except Exception as exc:
                m.status = f"Formatfehler: {exc}"
                m.proposed_name = ""
                continue

            if new_name in existing_new_names:
                m.status = "Doppelter Zielname"
            elif (m.path.parent / new_name).exists() and new_name != m.current_name:
                m.status = "Zieldatei existiert bereits"
            else:
                m.status = "OK"

            existing_new_names.add(new_name)
            m.proposed_name = new_name

        self.after(0, self.refresh_files_tree)
        self.set_status("TMDb-Vorschau erstellt. Bitte prüfen, dann Rename bestätigen.")

    def make_new_name(self, media_file: MediaFile) -> str:
        if media_file.episode is None:
            raise ValueError("Episode fehlt.")

        season_value = media_file.season if media_file.season is not None else 1
        abs_value = media_file.detected_absolute_episode or media_file.episode

        safe_title = sanitize_filename(media_file.episode_title)
        safe_series = sanitize_filename(self.series_var.get().strip())

        new_name = self.format_var.get().format(
            series=safe_series,
            season=season_value,
            episode=media_file.episode,
            abs_episode=abs_value,
            title=safe_title,
            ext=media_file.path.suffix,
        )

        return sanitize_filename_keep_extension(new_name, media_file.path.suffix)

    def edit_selected_row(self):
        selected = self.files_tree.selection()

        if len(selected) != 1:
            messagebox.showinfo("Auswahl", "Bitte genau eine Zeile auswählen.")
            return

        idx = int(selected[0])
        media_file = self.media_files[idx]

        try:
            default_new_name = self.make_new_name(media_file) if media_file.episode_title else media_file.proposed_name
        except Exception:
            default_new_name = media_file.proposed_name or media_file.current_name

        dialog = EditRowDialog(self, media_file, default_new_name)
        self.wait_window(dialog)

        if dialog.result is None:
            return

        media_file.season = dialog.result["season"]
        media_file.episode = dialog.result["episode"]
        media_file.episode_title = dialog.result["title"]
        media_file.proposed_name = sanitize_filename_keep_extension(dialog.result["new_name"], media_file.path.suffix)
        media_file.status = "OK" if dialog.result["status_ok"] else "Manuell geändert"

        if (media_file.path.parent / media_file.proposed_name).exists() and media_file.proposed_name != media_file.current_name:
            media_file.status = "Zieldatei existiert bereits"

        self.refresh_files_tree()
        self.status_var.set("Zeile manuell korrigiert.")

    def refresh_files_tree(self):
        for row in self.files_tree.get_children():
            self.files_tree.delete(row)

        for idx, m in enumerate(self.media_files):
            if m.detected_absolute_episode is not None:
                detected = f"Abs {m.detected_absolute_episode}"
            elif m.season is not None and m.episode is not None:
                detected = f"S{m.season:02d}E{m.episode:02d}"
            elif m.episode is not None:
                detected = f"E{m.episode:02d}"
            else:
                detected = ""

            self.files_tree.insert(
                "",
                "end",
                iid=str(idx),
                values=(
                    m.current_name,
                    detected,
                    "" if m.season is None else f"{m.season:02d}",
                    "" if m.episode is None else f"{m.episode:02d}",
                    m.episode_title,
                    m.proposed_name,
                    m.status,
                ),
            )

    def rename_files(self, selected_only: bool):
        if selected_only:
            selected = [int(i) for i in self.files_tree.selection()]
        else:
            selected = list(range(len(self.media_files)))

        targets = [
            self.media_files[i]
            for i in selected
            if self.media_files[i].status == "OK" and self.media_files[i].proposed_name
        ]

        if not targets:
            messagebox.showinfo("Keine gültigen Dateien", "Es gibt keine ausgewählten/gültigen Dateien mit Status OK.")
            return

        msg = f"{len(targets)} Datei(en) wirklich umbenennen?\n\nVorher bitte die Vorschau prüfen."

        if not messagebox.askyesno("Rename bestätigen", msg):
            return

        backup_path = self.write_backup_csv(targets)
        renamed = 0
        errors = []

        for m in targets:
            src = m.path
            dst = m.path.parent / m.proposed_name

            try:
                if src == dst:
                    continue

                os.rename(src, dst)
                m.path = dst
                m.current_name = dst.name
                m.status = "Umbenannt"
                renamed += 1

            except Exception as exc:
                m.status = f"Fehler: {exc}"
                errors.append(f"{src.name}: {exc}")

        self.refresh_files_tree()
        self.status_var.set(f"{renamed} Dateien umbenannt. Backup: {backup_path.name}")

        if errors:
            messagebox.showwarning("Teilweise Fehler", "\n".join(errors[:10]))
        else:
            messagebox.showinfo("Fertig", f"{renamed} Dateien wurden umbenannt.\nBackup-CSV:\n{backup_path}")

    def write_backup_csv(self, files: List[MediaFile]) -> Path:
        folder = Path(self.folder_var.get().strip())
        backup_dir = folder / "_rename_backups"
        backup_dir.mkdir(exist_ok=True)

        backup_path = backup_dir / f"rename_backup_{time.strftime('%Y%m%d_%H%M%S')}.csv"

        with backup_path.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow([
                "old_full_path",
                "new_full_path",
                "old_name",
                "new_name",
                "detected_absolute_episode",
                "season",
                "episode",
                "episode_title",
            ])

            for m in files:
                writer.writerow([
                    str(m.path),
                    str(m.path.parent / m.proposed_name),
                    m.current_name,
                    m.proposed_name,
                    m.detected_absolute_episode,
                    m.season,
                    m.episode,
                    m.episode_title,
                ])

        return backup_path

    def undo_from_backup_csv(self):
        folder_text = self.folder_var.get().strip()
        initial_dir = str(Path(folder_text) / "_rename_backups") if folder_text else str(Path.home())

        csv_path = filedialog.askopenfilename(
            title="Backup-CSV zum Rückgängig machen auswählen",
            initialdir=initial_dir if Path(initial_dir).exists() else str(Path.home()),
            filetypes=[("CSV-Dateien", "*.csv"), ("Alle Dateien", "*.*")],
        )

        if not csv_path:
            return

        csv_file = Path(csv_path)

        try:
            with csv_file.open("r", newline="", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f, delimiter=";")
                rows = list(reader)
        except Exception as exc:
            messagebox.showerror("Fehler", f"Backup-CSV konnte nicht gelesen werden:\n{exc}")
            return

        if not rows or "old_full_path" not in rows[0] or "new_full_path" not in rows[0]:
            messagebox.showerror("Fehler", "Diese CSV enthält nicht die erwarteten Spalten old_full_path und new_full_path.")
            return

        msg = (
            f"{len(rows)} Rename-Einträge aus dieser Backup-CSV rückgängig machen?\n\n"
            "Dabei werden vorhandene neue Dateinamen zurück auf die alten Dateinamen gesetzt."
        )

        if not messagebox.askyesno("Rename rückgängig machen", msg):
            return

        restored = 0
        skipped = []
        errors = []

        for row in reversed(rows):
            old_path = Path(row.get("old_full_path", ""))
            new_path = Path(row.get("new_full_path", ""))

            if not new_path.exists():
                skipped.append(f"Nicht gefunden: {new_path}")
                continue

            if old_path.exists():
                skipped.append(f"Alter Name existiert bereits: {old_path}")
                continue

            try:
                new_path.rename(old_path)
                restored += 1
            except Exception as exc:
                errors.append(f"{new_path.name}: {exc}")

        self.status_var.set(f"Undo abgeschlossen: {restored} Datei(en) wiederhergestellt.")

        details = []
        if skipped:
            details.append("Übersprungen:\n" + "\n".join(skipped[:10]))
        if errors:
            details.append("Fehler:\n" + "\n".join(errors[:10]))

        if details:
            messagebox.showwarning(
                "Undo teilweise abgeschlossen",
                f"{restored} Datei(en) wiederhergestellt.\n\n" + "\n\n".join(details),
            )
        else:
            messagebox.showinfo("Undo abgeschlossen", f"{restored} Datei(en) wurden wiederhergestellt.")

        if self.folder_var.get().strip():
            self.scan_folder()

    def open_backup_folder(self):
        folder_text = self.folder_var.get().strip()

        if not folder_text:
            messagebox.showinfo("Kein Ordner", "Bitte zuerst einen Ordner auswählen.")
            return

        folder = Path(folder_text) / "_rename_backups"
        folder.mkdir(exist_ok=True)
        os.startfile(folder)

    def set_status(self, msg: str):
        self.after(0, lambda: self.status_var.set(msg))

    def show_error(self, msg: str):
        self.after(0, lambda: messagebox.showerror("Fehler", msg))
        self.set_status("Fehler.")


def parse_season_episode(filename: str) -> Tuple[Optional[int], Optional[int]]:
    name = Path(filename).stem

    patterns = [
        r"(?i)S(?P<s>\d{1,2})[ ._\-]*E(?P<e>\d{1,4})(?:v\d+)?",
        r"(?i)(?P<s>\d{1,2})x(?P<e>\d{1,4})(?:v\d+)?",
        r"(?i)Season[ ._\-]*(?P<s>\d{1,2}).*Episode[ ._\-]*(?P<e>\d{1,4})(?:v\d+)?",
        r"(?i)Staffel[ ._\-]*(?P<s>\d{1,2}).*Folge[ ._\-]*(?P<e>\d{1,4})(?:v\d+)?",
    ]

    for pattern in patterns:
        match = re.search(pattern, name)

        if match:
            return int(match.group("s")), int(match.group("e"))

    tokens = re.findall(r"(?<!\d)(\d{1,4})(?:v\d+)?(?!\d)", name, flags=re.IGNORECASE)

    candidates: List[int] = []

    for token in tokens:
        try:
            value = int(token)
        except ValueError:
            continue

        if value in {360, 480, 540, 576, 720, 1080, 1440, 2160, 264, 265, 266}:
            continue
        if 1900 <= value <= 2099:
            continue

        if value > 0:
            candidates.append(value)

    if candidates:
        small = [n for n in candidates if n <= 300]
        if small:
            return None, small[0]
        return None, candidates[0]

    return None, None


def sanitize_filename(value: str) -> str:
    value = value.strip()
    value = re.sub(r"[\\/:*?\"<>|]", " - ", value)
    value = re.sub(r"\s+", " ", value)
    value = re.sub(r"\s+-\s+(?:-\s+)+", " - ", value)
    return value.strip(" .-") or "Untitled"


def sanitize_filename_keep_extension(filename: str, ext: str) -> str:
    ext = ext if ext.startswith(".") else f".{ext}"

    if filename.lower().endswith(ext.lower()):
        base = filename[:-len(ext)]
    else:
        base = filename

    return sanitize_filename(base) + ext


def natural_key(text: str):
    return [int(c) if c.isdigit() else c.lower() for c in re.split(r"(\d+)", text)]


def normalize_search(value: str) -> str:
    value = value.lower()
    value = re.sub(r"[^a-z0-9äöüßàâçéèêëîïôûùüÿñæœぁ-んァ-ン一-龯]+", " ", value, flags=re.IGNORECASE)
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def sanitize_anidb_client_name(value: str) -> str:
    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9_-]", "", value)
    return value or "seriesrenamer"


def sanitize_anidb_client_version(value: str) -> str:
    value = value.strip()
    value = re.sub(r"[^0-9]", "", value)
    return value or "1"


if __name__ == "__main__":
    app = SeriesRenamerApp()
    app.mainloop()
