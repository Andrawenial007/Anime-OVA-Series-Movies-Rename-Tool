import os
import re
import csv
import json
import time
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Dict, List, Tuple

try:
    import requests
except ImportError:
    requests = None


APP_TITLE = "Series Episode Renamer – TMDb / AniList v10"
CONFIG_FILE = Path.home() / ".series_episode_renamer_config.json"

VIDEO_EXTENSIONS = {
    ".mkv", ".mp4", ".avi", ".mov", ".wmv", ".m4v", ".ts", ".flv", ".webm"
}

APP_LANGUAGES = {
    "Deutsch": "de",
    "English": "en",
    "Français": "fr",
    "日本語": "ja",
}

METADATA_LANGUAGES = {
    "Deutsch (de-DE)": "de-DE",
    "English (en-US)": "en-US",
    "Français (fr-FR)": "fr-FR",
    "日本語 (ja-JP)": "ja-JP",
    "Italiano (it-IT)": "it-IT",
    "Español (es-ES)": "es-ES",
    "Português (pt-PT)": "pt-PT",
}

DATA_SOURCES = [
    "TMDb Multi Search",
    "AniList Suche + TMDb Episoden",
]

TR = {
    "de": {
        "title": "Series Episode Renamer – TMDb / AniList v10",
        "section1": "1. Ordner, Serie und Quellen",
        "folder": "Ordner:",
        "browse": "Auswählen",
        "recursive": "Unterordner scannen",
        "series_title": "Serientitel:",
        "search": "Suchen",
        "use_folder": "Titel aus Ordner übernehmen",
        "source": "Quelle:",
        "year": "Jahr optional:",
        "metadata_language": "TMDb-Sprache:",
        "app_language": "App-Sprache:",
        "apply_language": "Sprache anwenden",
        "season_override": "Season erzwingen optional:",
        "tmdb_key": "TMDb API Key oder Read Access Token:",
        "scan_files": "Dateien scannen",
        "save_config": "Config speichern",
        "manual_tmdb": "TMDb-Link oder ID optional:",
        "load_tmdb": "TMDb-Link/ID laden",
        "tv_format": "TV Rename-Format:",
        "movie_format": "Movie Rename-Format:",
        "absolute_map": "Anime/absolute Nummerierung automatisch auf TMDb-Seasons mappen",
        "hint": "Hinweis: TMDb Multi Search findet TV-Serien und Movies. AniList ist nur Suchhilfe; Episodentitel kommen von TMDb.",
        "results": "2. Suchresultate",
        "preview": "3. Vorschau vor dem Umbenennen",
        "provider": "Quelle",
        "type": "Typ",
        "id": "ID",
        "name": "Name",
        "year_col": "Jahr",
        "episodes": "Folgen",
        "original": "Original",
        "old": "Aktueller Dateiname",
        "detected": "Erkannt",
        "season": "S",
        "episode": "E",
        "ep_title": "Folgentitel",
        "new": "Neuer Dateiname",
        "status": "Status",
        "build_preview": "Folgentitel laden + Vorschau erstellen",
        "edit_row": "Ausgewählte Zeile bearbeiten",
        "rename_selected": "Ausgewählte umbenennen",
        "rename_all": "Alle gültigen umbenennen",
        "undo": "Rename rückgängig...",
        "open_backup": "Backup-CSV öffnen",
        "ready": "Bereit.",
        "valid_folder": "Bitte einen gültigen Ordner auswählen.",
        "enter_title": "Bitte Serientitel eingeben.",
        "searching": "Suche über {source}...",
        "results_found": "{count} Resultate gefunden.",
        "no_files": "Keine Videodateien gefunden.",
        "select_result": "Bitte zuerst einen TMDb-Treffer auswählen.",
        "tmdb_only": "AniList ist nur als Suchhilfe eingebaut. Für Vorschau bitte einen TMDb-TV- oder TMDb-Movie-Treffer auswählen.",
        "loading_tv": "Lade TMDb-Folgentitel...",
        "preview_done": "Vorschau erstellt. Bitte prüfen, dann Rename bestätigen.",
        "movie_preview_done": "Movie-Vorschau erstellt. Bitte prüfen, dann Rename bestätigen.",
        "not_recognized": "S/E nicht erkannt",
        "episode_not_found": "Folgentitel nicht gefunden",
        "target_exists": "Zieldatei existiert bereits",
        "duplicate": "Doppelter Zielname",
        "ok": "OK",
        "movie_multiple": "Movie-Treffer ausgewählt. Für Movie-Rename bitte genau eine Datei auswählen oder die restlichen Zeilen manuell prüfen.",
        "config_saved": "Config gespeichert.",
        "tmdb_loaded": "TMDb-Link/ID geladen.",
        "invalid_tmdb": "TMDb-Link/ID konnte nicht erkannt werden.",
        "movie": "Movie",
        "tv": "TV",
        "edit_title": "Zeile manuell korrigieren",
        "current_file": "Aktueller Dateiname:",
        "new_filename": "Neuer Dateiname:",
        "set_ok": "Status auf OK setzen",
        "cancel": "Abbrechen",
        "apply": "Übernehmen",
        "select_one": "Bitte genau eine Zeile auswählen.",
        "row_fixed": "Zeile manuell korrigiert.",
        "no_valid": "Es gibt keine ausgewählten/gültigen Dateien mit Status OK.",
        "confirm_rename": "{count} Datei(en) wirklich umbenennen?\n\nVorher bitte die Vorschau prüfen.",
        "done": "Fertig",
        "renamed": "{count} Dateien wurden umbenannt.\nBackup-CSV:\n{path}",
        "partial_errors": "Teilweise Fehler",
        "undo_title": "Backup-CSV zum Rückgängig machen auswählen",
        "undo_confirm": "{count} Rename-Einträge aus dieser Backup-CSV rückgängig machen?\n\nDabei werden vorhandene neue Dateinamen zurück auf die alten Dateinamen gesetzt.",
        "undo_done": "{count} Datei(en) wurden wiederhergestellt.",
    },
    "en": {
        "title": "Series Episode Renamer – TMDb / AniList v10",
        "section1": "1. Folder, title and sources",
        "folder": "Folder:",
        "browse": "Browse",
        "recursive": "Scan subfolders",
        "series_title": "Series title:",
        "search": "Search",
        "use_folder": "Use folder name as title",
        "source": "Source:",
        "year": "Year optional:",
        "metadata_language": "TMDb language:",
        "app_language": "App language:",
        "apply_language": "Apply language",
        "season_override": "Force season optional:",
        "tmdb_key": "TMDb API key or read access token:",
        "scan_files": "Scan files",
        "save_config": "Save config",
        "manual_tmdb": "TMDb link or ID optional:",
        "load_tmdb": "Load TMDb link/ID",
        "tv_format": "TV rename format:",
        "movie_format": "Movie rename format:",
        "absolute_map": "Map anime/absolute numbering automatically to TMDb seasons",
        "hint": "Note: TMDb Multi Search finds TV shows and movies. AniList is only a search helper; episode titles come from TMDb.",
        "results": "2. Search results",
        "preview": "3. Preview before renaming",
        "provider": "Source",
        "type": "Type",
        "id": "ID",
        "name": "Name",
        "year_col": "Year",
        "episodes": "Episodes",
        "original": "Original",
        "old": "Current filename",
        "detected": "Detected",
        "season": "S",
        "episode": "E",
        "ep_title": "Episode title",
        "new": "New filename",
        "status": "Status",
        "build_preview": "Load episode titles + build preview",
        "edit_row": "Edit selected row",
        "rename_selected": "Rename selected",
        "rename_all": "Rename all valid",
        "undo": "Undo rename...",
        "open_backup": "Open backup CSV folder",
        "ready": "Ready.",
        "valid_folder": "Please select a valid folder.",
        "enter_title": "Please enter a title.",
        "searching": "Searching via {source}...",
        "results_found": "{count} results found.",
        "no_files": "No video files found.",
        "select_result": "Please select a TMDb result first.",
        "tmdb_only": "AniList is only a search helper. For preview, select a TMDb TV or TMDb Movie result.",
        "loading_tv": "Loading TMDb episode titles...",
        "preview_done": "Preview created. Please check it before confirming rename.",
        "movie_preview_done": "Movie preview created. Please check it before confirming rename.",
        "not_recognized": "S/E not detected",
        "episode_not_found": "Episode title not found",
        "target_exists": "Target file already exists",
        "duplicate": "Duplicate target name",
        "ok": "OK",
        "movie_multiple": "Movie result selected. For movie rename, select exactly one file or manually check remaining rows.",
        "config_saved": "Config saved.",
        "tmdb_loaded": "TMDb link/ID loaded.",
        "invalid_tmdb": "TMDb link/ID could not be recognized.",
        "movie": "Movie",
        "tv": "TV",
        "edit_title": "Manually edit row",
        "current_file": "Current filename:",
        "new_filename": "New filename:",
        "set_ok": "Set status to OK",
        "cancel": "Cancel",
        "apply": "Apply",
        "select_one": "Please select exactly one row.",
        "row_fixed": "Row manually corrected.",
        "no_valid": "There are no selected/valid files with status OK.",
        "confirm_rename": "Really rename {count} file(s)?\n\nPlease check the preview first.",
        "done": "Done",
        "renamed": "{count} files were renamed.\nBackup CSV:\n{path}",
        "partial_errors": "Partial errors",
        "undo_title": "Select backup CSV for undo",
        "undo_confirm": "Undo {count} rename entries from this backup CSV?\n\nExisting new filenames will be renamed back to the old filenames.",
        "undo_done": "{count} file(s) restored.",
    },
    "fr": {
        "title": "Series Episode Renamer – TMDb / AniList v10",
        "section1": "1. Dossier, titre et sources",
        "folder": "Dossier :",
        "browse": "Choisir",
        "recursive": "Scanner les sous-dossiers",
        "series_title": "Titre de la série :",
        "search": "Rechercher",
        "use_folder": "Utiliser le nom du dossier",
        "source": "Source :",
        "year": "Année optionnelle :",
        "metadata_language": "Langue TMDb :",
        "app_language": "Langue de l'app :",
        "apply_language": "Appliquer la langue",
        "season_override": "Forcer la saison optionnel :",
        "tmdb_key": "Clé API TMDb ou read access token :",
        "scan_files": "Scanner les fichiers",
        "save_config": "Sauver config",
        "manual_tmdb": "Lien ou ID TMDb optionnel :",
        "load_tmdb": "Charger lien/ID TMDb",
        "tv_format": "Format renommage TV :",
        "movie_format": "Format renommage Movie :",
        "absolute_map": "Mapper automatiquement la numérotation anime/absolue vers les saisons TMDb",
        "hint": "Note : TMDb Multi Search trouve séries TV et films. AniList sert uniquement d'aide à la recherche ; les titres d'épisodes viennent de TMDb.",
        "results": "2. Résultats de recherche",
        "preview": "3. Aperçu avant renommage",
        "provider": "Source",
        "type": "Type",
        "id": "ID",
        "name": "Nom",
        "year_col": "Année",
        "episodes": "Épisodes",
        "original": "Original",
        "old": "Nom actuel",
        "detected": "Détecté",
        "season": "S",
        "episode": "E",
        "ep_title": "Titre épisode",
        "new": "Nouveau nom",
        "status": "Statut",
        "build_preview": "Charger les titres + créer aperçu",
        "edit_row": "Modifier la ligne sélectionnée",
        "rename_selected": "Renommer sélection",
        "rename_all": "Renommer tous valides",
        "undo": "Annuler renommage...",
        "open_backup": "Ouvrir dossier CSV backup",
        "ready": "Prêt.",
        "valid_folder": "Veuillez choisir un dossier valide.",
        "enter_title": "Veuillez entrer un titre.",
        "searching": "Recherche via {source}...",
        "results_found": "{count} résultats trouvés.",
        "no_files": "Aucun fichier vidéo trouvé.",
        "select_result": "Veuillez d'abord sélectionner un résultat TMDb.",
        "tmdb_only": "AniList sert uniquement d'aide à la recherche. Pour l'aperçu, sélectionnez un résultat TMDb TV ou Movie.",
        "loading_tv": "Chargement des titres TMDb...",
        "preview_done": "Aperçu créé. Veuillez vérifier avant de renommer.",
        "movie_preview_done": "Aperçu Movie créé. Veuillez vérifier avant de renommer.",
        "not_recognized": "S/E non détecté",
        "episode_not_found": "Titre épisode introuvable",
        "target_exists": "Le fichier cible existe déjà",
        "duplicate": "Nom cible dupliqué",
        "ok": "OK",
        "movie_multiple": "Résultat Movie sélectionné. Pour un film, sélectionnez exactement un fichier ou vérifiez manuellement les autres lignes.",
        "config_saved": "Config sauvée.",
        "tmdb_loaded": "Lien/ID TMDb chargé.",
        "invalid_tmdb": "Lien/ID TMDb non reconnu.",
        "movie": "Movie",
        "tv": "TV",
        "edit_title": "Corriger la ligne manuellement",
        "current_file": "Nom actuel :",
        "new_filename": "Nouveau nom :",
        "set_ok": "Mettre le statut sur OK",
        "cancel": "Annuler",
        "apply": "Appliquer",
        "select_one": "Veuillez sélectionner exactement une ligne.",
        "row_fixed": "Ligne corrigée manuellement.",
        "no_valid": "Aucun fichier sélectionné/valide avec statut OK.",
        "confirm_rename": "Renommer vraiment {count} fichier(s) ?\n\nVeuillez vérifier l'aperçu avant.",
        "done": "Terminé",
        "renamed": "{count} fichiers ont été renommés.\nCSV backup :\n{path}",
        "partial_errors": "Erreurs partielles",
        "undo_title": "Sélectionner CSV backup pour annulation",
        "undo_confirm": "Annuler {count} entrées de renommage depuis ce CSV ?\n\nLes nouveaux noms existants seront remis aux anciens noms.",
        "undo_done": "{count} fichier(s) restauré(s).",
    },
    "ja": {
        "title": "Series Episode Renamer – TMDb / AniList v10",
        "section1": "1. フォルダー・タイトル・ソース",
        "folder": "フォルダー:",
        "browse": "選択",
        "recursive": "サブフォルダーもスキャン",
        "series_title": "タイトル:",
        "search": "検索",
        "use_folder": "フォルダー名を使う",
        "source": "ソース:",
        "year": "年（任意）:",
        "metadata_language": "TMDb言語:",
        "app_language": "アプリ言語:",
        "apply_language": "言語を適用",
        "season_override": "シーズン固定（任意）:",
        "tmdb_key": "TMDb APIキーまたはRead Access Token:",
        "scan_files": "ファイルをスキャン",
        "save_config": "設定を保存",
        "manual_tmdb": "TMDbリンクまたはID（任意）:",
        "load_tmdb": "TMDbリンク/IDを読み込む",
        "tv_format": "TVリネーム形式:",
        "movie_format": "Movieリネーム形式:",
        "absolute_map": "アニメの絶対話数をTMDbシーズンへ自動マップ",
        "hint": "注意: TMDb Multi SearchはTVとMovieを検索します。AniListは検索補助のみで、エピソード名はTMDbから取得します。",
        "results": "2. 検索結果",
        "preview": "3. リネーム前プレビュー",
        "provider": "ソース",
        "type": "タイプ",
        "id": "ID",
        "name": "名前",
        "year_col": "年",
        "episodes": "話数",
        "original": "原題",
        "old": "現在のファイル名",
        "detected": "検出",
        "season": "S",
        "episode": "E",
        "ep_title": "エピソード名",
        "new": "新しいファイル名",
        "status": "状態",
        "build_preview": "エピソード名取得 + プレビュー作成",
        "edit_row": "選択行を編集",
        "rename_selected": "選択をリネーム",
        "rename_all": "有効な全てをリネーム",
        "undo": "リネームを元に戻す...",
        "open_backup": "Backup CSVフォルダーを開く",
        "ready": "準備完了。",
        "valid_folder": "有効なフォルダーを選択してください。",
        "enter_title": "タイトルを入力してください。",
        "searching": "{source}で検索中...",
        "results_found": "{count}件見つかりました。",
        "no_files": "動画ファイルが見つかりません。",
        "select_result": "まずTMDb結果を選択してください。",
        "tmdb_only": "AniListは検索補助のみです。プレビューにはTMDb TVまたはTMDb Movieを選択してください。",
        "loading_tv": "TMDbエピソード名を読み込み中...",
        "preview_done": "プレビュー作成完了。リネーム前に確認してください。",
        "movie_preview_done": "Movieプレビュー作成完了。リネーム前に確認してください。",
        "not_recognized": "S/E未検出",
        "episode_not_found": "エピソード名なし",
        "target_exists": "対象ファイルは既に存在します",
        "duplicate": "重複したファイル名",
        "ok": "OK",
        "movie_multiple": "Movie結果です。Movieリネームは1ファイルを選択するか、残りを手動確認してください。",
        "config_saved": "設定を保存しました。",
        "tmdb_loaded": "TMDbリンク/IDを読み込みました。",
        "invalid_tmdb": "TMDbリンク/IDを認識できません。",
        "movie": "Movie",
        "tv": "TV",
        "edit_title": "行を手動修正",
        "current_file": "現在のファイル名:",
        "new_filename": "新しいファイル名:",
        "set_ok": "状態をOKにする",
        "cancel": "キャンセル",
        "apply": "適用",
        "select_one": "1行だけ選択してください。",
        "row_fixed": "行を手動修正しました。",
        "no_valid": "OK状態の選択/有効ファイルがありません。",
        "confirm_rename": "{count}個のファイルをリネームしますか？\n\nプレビューを先に確認してください。",
        "done": "完了",
        "renamed": "{count}個のファイルをリネームしました。\nBackup CSV:\n{path}",
        "partial_errors": "一部エラー",
        "undo_title": "元に戻すBackup CSVを選択",
        "undo_confirm": "このBackup CSVから{count}件のリネームを元に戻しますか？\n\n新しい名前を古い名前へ戻します。",
        "undo_done": "{count}個のファイルを復元しました。",
    },
}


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
    media_type: str
    id: str
    name: str
    original_name: str
    first_air_date: str
    overview: str
    tmdb_id: Optional[int] = None
    anilist_id: Optional[int] = None
    episode_count: Optional[int] = None
    season_hint: Optional[int] = None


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

    def search_multi(self, query: str, year: str = "") -> List[SearchResult]:
        params = {"query": query, "include_adult": "false"}
        data = self.get("/search/multi", params)
        results: List[SearchResult] = []

        year_filter = year.strip() if year.strip().isdigit() else ""

        for item in data.get("results", [])[:40]:
            media_type = item.get("media_type")

            if media_type not in {"tv", "movie"}:
                continue

            if media_type == "tv":
                name = item.get("name") or ""
                original = item.get("original_name") or ""
                date = item.get("first_air_date") or ""
            else:
                name = item.get("title") or ""
                original = item.get("original_title") or ""
                date = item.get("release_date") or ""

            if year_filter and not date.startswith(year_filter):
                continue

            tmdb_id = int(item.get("id"))
            results.append(SearchResult(
                provider="TMDb",
                media_type=media_type,
                id=str(tmdb_id),
                name=name,
                original_name=original,
                first_air_date=date,
                overview=item.get("overview") or "",
                tmdb_id=tmdb_id,
            ))

        return results[:20]

    def load_direct(self, media_type: str, tmdb_id: int) -> SearchResult:
        if media_type == "tv":
            data = self.get(f"/tv/{tmdb_id}")
            name = data.get("name") or ""
            original = data.get("original_name") or ""
            date = data.get("first_air_date") or ""
            ep_count = data.get("number_of_episodes")
        elif media_type == "movie":
            data = self.get(f"/movie/{tmdb_id}")
            name = data.get("title") or ""
            original = data.get("original_title") or ""
            date = data.get("release_date") or ""
            ep_count = None
        else:
            raise RuntimeError("Invalid TMDb media type.")

        return SearchResult(
            provider="TMDb",
            media_type=media_type,
            id=str(tmdb_id),
            name=name,
            original_name=original,
            first_air_date=date,
            overview=data.get("overview") or "",
            tmdb_id=tmdb_id,
            episode_count=ep_count,
        )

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
              }
              episodes
              description(asHtml: false)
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
                media_type="anime",
                id=str(item.get("id")),
                name=name,
                original_name=original,
                first_air_date=first_air_date,
                overview=overview,
                anilist_id=int(item.get("id")),
                episode_count=item.get("episodes"),
            ))

        return results


class EditRowDialog(tk.Toplevel):
    def __init__(self, parent, media_file: MediaFile, default_new_name: str):
        super().__init__(parent)
        self.app = parent
        self.title(parent.t("edit_title"))
        self.resizable(False, False)
        self.result = None

        self.season_var = tk.StringVar(value="" if media_file.season is None else str(media_file.season))
        self.episode_var = tk.StringVar(value="" if media_file.episode is None else str(media_file.episode))
        self.title_var = tk.StringVar(value=media_file.episode_title)
        self.new_name_var = tk.StringVar(value=media_file.proposed_name or default_new_name)
        self.status_ok_var = tk.BooleanVar(value=True)

        frame = ttk.Frame(self, padding=12)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text=parent.t("current_file")).grid(row=0, column=0, sticky="w")
        ttk.Label(frame, text=media_file.current_name, width=90).grid(row=0, column=1, sticky="w", padx=8)

        ttk.Label(frame, text=parent.t("season") + ":").grid(row=1, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(frame, textvariable=self.season_var, width=10).grid(row=1, column=1, sticky="w", padx=8, pady=(8, 0))

        ttk.Label(frame, text=parent.t("episode") + ":").grid(row=2, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(frame, textvariable=self.episode_var, width=10).grid(row=2, column=1, sticky="w", padx=8, pady=(8, 0))

        ttk.Label(frame, text=parent.t("ep_title") + ":").grid(row=3, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(frame, textvariable=self.title_var, width=95).grid(row=3, column=1, sticky="ew", padx=8, pady=(8, 0))

        ttk.Label(frame, text=parent.t("new_filename")).grid(row=4, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(frame, textvariable=self.new_name_var, width=95).grid(row=4, column=1, sticky="ew", padx=8, pady=(8, 0))

        ttk.Checkbutton(frame, text=parent.t("set_ok"), variable=self.status_ok_var).grid(
            row=5, column=1, sticky="w", padx=8, pady=(8, 0)
        )

        buttons = ttk.Frame(frame)
        buttons.grid(row=6, column=0, columnspan=2, sticky="e", pady=(14, 0))

        ttk.Button(buttons, text=parent.t("cancel"), command=self.cancel).pack(side="right")
        ttk.Button(buttons, text=parent.t("apply"), command=self.ok).pack(side="right", padx=(0, 8))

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
            messagebox.showerror("Error", "Season / episode must be numeric or empty.", parent=self)
            return

        title = self.title_var.get().strip()
        new_name = self.new_name_var.get().strip()

        if not new_name:
            messagebox.showerror("Error", "New filename must not be empty.", parent=self)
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

        self.folder_var = tk.StringVar()
        self.series_var = tk.StringVar()
        self.year_var = tk.StringVar()
        self.season_override_var = tk.StringVar()
        self.api_var = tk.StringVar()
        self.manual_tmdb_var = tk.StringVar()
        self.tv_format_var = tk.StringVar(value="{series} - S{season:02d}E{episode:02d} - {title}{ext}")
        self.movie_format_var = tk.StringVar(value="{title} ({year}){ext}")

        self.app_language_label_var = tk.StringVar(value="Deutsch")
        self.metadata_language_label_var = tk.StringVar(value="Deutsch (de-DE)")
        self.data_source_var = tk.StringVar(value="TMDb Multi Search")

        self.recursive_var = tk.BooleanVar(value=False)
        self.use_folder_as_title_var = tk.BooleanVar(value=True)
        self.absolute_numbering_var = tk.BooleanVar(value=True)

        self.selected_result: Optional[SearchResult] = None
        self.media_files: List[MediaFile] = []
        self.result_map: Dict[str, SearchResult] = {}
        self.ui_widgets = []

        self.load_config()
        self.set_window_title()
        self.build_ui()

    def app_lang(self) -> str:
        return APP_LANGUAGES.get(self.app_language_label_var.get(), "de")

    def t(self, key: str, **kwargs) -> str:
        text = TR.get(self.app_lang(), TR["de"]).get(key, TR["de"].get(key, key))
        return text.format(**kwargs) if kwargs else text

    def metadata_language_code(self) -> str:
        return METADATA_LANGUAGES.get(self.metadata_language_label_var.get(), "de-DE")

    def set_window_title(self):
        self.title(self.t("title"))

    def load_config(self):
        if not CONFIG_FILE.exists():
            return

        try:
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            self.api_var.set(data.get("tmdb_api", data.get("api", "")))

            app_lang = data.get("app_language", "de")
            app_label = next((label for label, code in APP_LANGUAGES.items() if code == app_lang), "Deutsch")
            self.app_language_label_var.set(app_label)

            metadata_lang = data.get("metadata_language", data.get("language", "de-DE"))
            meta_label = next((label for label, code in METADATA_LANGUAGES.items() if code == metadata_lang), "Deutsch (de-DE)")
            self.metadata_language_label_var.set(meta_label)

            self.tv_format_var.set(data.get("tv_format", "{series} - S{season:02d}E{episode:02d} - {title}{ext}"))
            self.movie_format_var.set(data.get("movie_format", "{title} ({year}){ext}"))
            self.absolute_numbering_var.set(bool(data.get("absolute_numbering", True)))
            self.data_source_var.set(data.get("data_source", "TMDb Multi Search"))
            if self.data_source_var.get() == "TMDb":
                self.data_source_var.set("TMDb Multi Search")
        except Exception:
            pass

    def save_config(self):
        data = {
            "tmdb_api": self.api_var.get().strip(),
            "app_language": self.app_lang(),
            "metadata_language": self.metadata_language_code(),
            "tv_format": self.tv_format_var.get().strip(),
            "movie_format": self.movie_format_var.get().strip(),
            "absolute_numbering": self.absolute_numbering_var.get(),
            "data_source": self.data_source_var.get(),
        }

        try:
            CONFIG_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
            self.status_var.set(self.t("config_saved"))
        except Exception as exc:
            messagebox.showerror("Error", f"Config could not be saved:\n{exc}")

    def rebuild_ui(self):
        self.set_window_title()
        for widget in self.winfo_children():
            widget.destroy()
        self.build_ui()
        self.refresh_files_tree()
        self.refresh_results_tree()

    def build_ui(self):
        self.geometry("1600x920")
        self.minsize(1300, 780)

        root = ttk.Frame(self, padding=10)
        root.pack(fill="both", expand=True)

        top = ttk.LabelFrame(root, text=self.t("section1"), padding=10)
        top.pack(fill="x")

        ttk.Label(top, text=self.t("folder")).grid(row=0, column=0, sticky="w")
        ttk.Entry(top, textvariable=self.folder_var).grid(row=0, column=1, sticky="ew", padx=6)
        ttk.Button(top, text=self.t("browse"), command=self.choose_folder).grid(row=0, column=2)
        ttk.Checkbutton(top, text=self.t("recursive"), variable=self.recursive_var).grid(row=0, column=3, padx=8, sticky="w")

        ttk.Label(top, text=self.t("series_title")).grid(row=1, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(top, textvariable=self.series_var).grid(row=1, column=1, sticky="ew", padx=6, pady=(8, 0))
        ttk.Button(top, text=self.t("search"), command=self.search_threaded).grid(row=1, column=2, pady=(8, 0))
        ttk.Checkbutton(top, text=self.t("use_folder"), variable=self.use_folder_as_title_var).grid(row=1, column=3, padx=8, pady=(8, 0), sticky="w")

        ttk.Label(top, text=self.t("source")).grid(row=2, column=0, sticky="w", pady=(8, 0))
        ttk.Combobox(top, textvariable=self.data_source_var, values=DATA_SOURCES, width=32, state="readonly").grid(row=2, column=1, sticky="w", padx=6, pady=(8, 0))

        ttk.Label(top, text=self.t("year")).grid(row=2, column=1, sticky="w", padx=(285, 0), pady=(8, 0))
        ttk.Entry(top, textvariable=self.year_var, width=10).grid(row=2, column=1, sticky="w", padx=(380, 0), pady=(8, 0))

        ttk.Label(top, text=self.t("metadata_language")).grid(row=2, column=1, sticky="w", padx=(470, 0), pady=(8, 0))
        ttk.Combobox(top, textvariable=self.metadata_language_label_var, values=list(METADATA_LANGUAGES.keys()), width=18, state="readonly").grid(row=2, column=1, sticky="w", padx=(570, 0), pady=(8, 0))

        ttk.Label(top, text=self.t("app_language")).grid(row=2, column=2, sticky="e", pady=(8, 0))
        app_lang_frame = ttk.Frame(top)
        app_lang_frame.grid(row=2, column=3, sticky="w", padx=8, pady=(8, 0))
        ttk.Combobox(app_lang_frame, textvariable=self.app_language_label_var, values=list(APP_LANGUAGES.keys()), width=12, state="readonly").pack(side="left")
        ttk.Button(app_lang_frame, text=self.t("apply_language"), command=self.rebuild_ui).pack(side="left", padx=(6, 0))

        ttk.Label(top, text=self.t("season_override")).grid(row=3, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(top, textvariable=self.season_override_var, width=8).grid(row=3, column=1, sticky="w", padx=6, pady=(8, 0))

        ttk.Label(top, text=self.t("tmdb_key")).grid(row=4, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(top, textvariable=self.api_var, show="*").grid(row=4, column=1, sticky="ew", padx=6, pady=(8, 0))
        ttk.Button(top, text=self.t("scan_files"), command=self.scan_folder).grid(row=4, column=2, pady=(8, 0))
        ttk.Button(top, text=self.t("save_config"), command=self.save_config).grid(row=4, column=3, sticky="w", pady=(8, 0))

        ttk.Label(top, text=self.t("manual_tmdb")).grid(row=5, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(top, textvariable=self.manual_tmdb_var).grid(row=5, column=1, sticky="ew", padx=6, pady=(8, 0))
        ttk.Button(top, text=self.t("load_tmdb"), command=self.load_manual_tmdb_threaded).grid(row=5, column=2, pady=(8, 0))

        ttk.Label(top, text=self.t("tv_format")).grid(row=6, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(top, textvariable=self.tv_format_var).grid(row=6, column=1, columnspan=3, sticky="ew", padx=6, pady=(8, 0))

        ttk.Label(top, text=self.t("movie_format")).grid(row=7, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(top, textvariable=self.movie_format_var).grid(row=7, column=1, columnspan=3, sticky="ew", padx=6, pady=(8, 0))

        ttk.Checkbutton(
            top,
            text=self.t("absolute_map"),
            variable=self.absolute_numbering_var,
        ).grid(row=8, column=1, columnspan=3, sticky="w", padx=6, pady=(8, 0))

        ttk.Label(
            top,
            text=self.t("hint"),
        ).grid(row=9, column=1, columnspan=3, sticky="w", padx=6, pady=(4, 0))

        top.columnconfigure(1, weight=1)

        middle = ttk.PanedWindow(root, orient="horizontal")
        middle.pack(fill="both", expand=True, pady=10)

        results_frame = ttk.LabelFrame(middle, text=self.t("results"), padding=8)
        middle.add(results_frame, weight=1)

        self.results_tree = ttk.Treeview(
            results_frame,
            columns=("provider", "type", "id", "name", "year", "episodes", "original"),
            show="headings",
            height=10,
        )

        headings = {
            "provider": self.t("provider"),
            "type": self.t("type"),
            "id": self.t("id"),
            "name": self.t("name"),
            "year": self.t("year_col"),
            "episodes": self.t("episodes"),
            "original": self.t("original"),
        }

        for col, text in headings.items():
            self.results_tree.heading(col, text=text)

        self.results_tree.column("provider", width=75, anchor="center")
        self.results_tree.column("type", width=65, anchor="center")
        self.results_tree.column("id", width=80, anchor="center")
        self.results_tree.column("name", width=220)
        self.results_tree.column("year", width=60, anchor="center")
        self.results_tree.column("episodes", width=60, anchor="center")
        self.results_tree.column("original", width=220)

        self.results_tree.pack(fill="both", expand=True)
        self.results_tree.bind("<<TreeviewSelect>>", self.on_result_select)

        files_frame = ttk.LabelFrame(middle, text=self.t("preview"), padding=8)
        middle.add(files_frame, weight=3)

        columns = ("old", "detected", "season", "episode", "title", "new", "status")
        self.files_tree = ttk.Treeview(files_frame, columns=columns, show="headings", selectmode="extended")

        for col, text, width in [
            ("old", self.t("old"), 280),
            ("detected", self.t("detected"), 90),
            ("season", self.t("season"), 45),
            ("episode", self.t("episode"), 45),
            ("title", self.t("ep_title"), 250),
            ("new", self.t("new"), 450),
            ("status", self.t("status"), 180),
        ]:
            self.files_tree.heading(col, text=text)
            self.files_tree.column(col, width=width, anchor="w")

        self.files_tree.pack(fill="both", expand=True)
        self.files_tree.bind("<Double-1>", lambda _e: self.edit_selected_row())

        bottom = ttk.Frame(root)
        bottom.pack(fill="x")

        ttk.Button(bottom, text=self.t("build_preview"), command=self.build_preview_threaded).pack(side="left")
        ttk.Button(bottom, text=self.t("edit_row"), command=self.edit_selected_row).pack(side="left", padx=(8, 0))
        ttk.Button(bottom, text=self.t("rename_selected"), command=lambda: self.rename_files(selected_only=True)).pack(side="left", padx=(8, 0))
        ttk.Button(bottom, text=self.t("rename_all"), command=lambda: self.rename_files(selected_only=False)).pack(side="left", padx=(8, 0))
        ttk.Button(bottom, text=self.t("undo"), command=self.undo_from_backup_csv).pack(side="left", padx=(8, 0))
        ttk.Button(bottom, text=self.t("open_backup"), command=self.open_backup_folder).pack(side="left", padx=(8, 0))

        self.status_var = tk.StringVar(value=self.t("ready"))
        ttk.Label(bottom, textvariable=self.status_var).pack(side="right")

        self.refresh_results_tree()
        self.refresh_files_tree()

    def choose_folder(self):
        folder = filedialog.askdirectory(title=self.t("folder"))
        if not folder:
            return

        self.folder_var.set(folder)

        if self.use_folder_as_title_var.get():
            self.series_var.set(Path(folder).name.replace(".", " ").replace("_", " ").strip())

    def scan_folder(self):
        folder = Path(self.folder_var.get().strip())

        if not folder.exists() or not folder.is_dir():
            messagebox.showerror("Error", self.t("valid_folder"))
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
        self.status_var.set(f"{len(self.media_files)} Videodateien gefunden." if self.app_lang() == "de" else f"{len(self.media_files)} video files found.")

    def search_threaded(self):
        threading.Thread(target=self.search, daemon=True).start()

    def search(self):
        try:
            query = self.series_var.get().strip()
            if not query:
                raise RuntimeError(self.t("enter_title"))

            source = self.data_source_var.get()
            self.set_status(self.t("searching", source=source))

            if source == "TMDb Multi Search":
                client = TmdbClient(self.api_var.get(), self.metadata_language_code())
                results = client.search_multi(query, self.year_var.get())
            else:
                results = AniListClient().search_anime(query)

            self.result_map = {str(idx): result for idx, result in enumerate(results)}
            self.after(0, self.refresh_results_tree)
            self.set_status(self.t("results_found", count=len(results)))

        except Exception as exc:
            self.show_error(str(exc))

    def refresh_results_tree(self):
        if not hasattr(self, "results_tree"):
            return

        for row in self.results_tree.get_children():
            self.results_tree.delete(row)

        for iid, result in self.result_map.items():
            year = result.first_air_date[:4] if result.first_air_date else ""
            episodes = "" if result.episode_count is None else str(result.episode_count)
            media_type_label = self.t("movie") if result.media_type == "movie" else self.t("tv") if result.media_type == "tv" else "AniList"

            self.results_tree.insert(
                "",
                "end",
                iid=iid,
                values=(result.provider, media_type_label, result.id, result.name, year, episodes, result.original_name),
            )

        if self.result_map:
            first = next(iter(self.result_map.keys()))
            self.results_tree.selection_set(first)
            self.results_tree.focus(first)
            self.selected_result = self.result_map[first]

    def on_result_select(self, _event=None):
        selected = self.results_tree.selection()

        if selected:
            self.selected_result = self.result_map.get(selected[0])

            if self.selected_result:
                self.series_var.set(self.selected_result.name)

    def load_manual_tmdb_threaded(self):
        threading.Thread(target=self.load_manual_tmdb, daemon=True).start()

    def load_manual_tmdb(self):
        try:
            manual = self.manual_tmdb_var.get().strip()
            parsed = parse_tmdb_manual_input(manual)
            if not parsed:
                raise RuntimeError(self.t("invalid_tmdb"))

            media_type, tmdb_id, season_hint = parsed
            client = TmdbClient(self.api_var.get(), self.metadata_language_code())
            result = client.load_direct(media_type, tmdb_id)
            result.season_hint = season_hint

            self.result_map = {"0": result}
            self.selected_result = result
            self.series_var.set(result.name)

            self.after(0, self.refresh_results_tree)
            self.set_status(self.t("tmdb_loaded"))

        except Exception as exc:
            self.show_error(str(exc))

    def build_preview_threaded(self):
        threading.Thread(target=self.build_preview, daemon=True).start()

    def build_preview(self):
        try:
            if not self.selected_result:
                raise RuntimeError(self.t("select_result"))

            if self.selected_result.provider != "TMDb":
                raise RuntimeError(self.t("tmdb_only"))

            if not self.media_files:
                self.scan_folder()
                if not self.media_files:
                    raise RuntimeError(self.t("no_files"))

            if self.selected_result.media_type == "movie":
                self.build_movie_preview()
            elif self.selected_result.media_type == "tv":
                self.build_tv_preview()
            else:
                raise RuntimeError(self.t("tmdb_only"))

        except Exception as exc:
            self.show_error(str(exc))

    def build_movie_preview(self):
        if not self.selected_result:
            raise RuntimeError(self.t("select_result"))

        if len(self.media_files) != 1:
            # Do not block entirely; mark only first row OK and warn in status.
            self.set_status(self.t("movie_multiple"))

        existing_new_names = set()
        year = self.selected_result.first_air_date[:4] if self.selected_result.first_air_date else ""

        for idx, m in enumerate(self.media_files):
            m.episode_title = self.selected_result.name

            try:
                new_name = self.movie_format_var.get().format(
                    title=sanitize_filename(self.selected_result.name),
                    original_title=sanitize_filename(self.selected_result.original_name or self.selected_result.name),
                    year=year,
                    tmdb_id=self.selected_result.tmdb_id or "",
                    ext=m.path.suffix,
                )
                new_name = sanitize_filename_keep_extension(new_name, m.path.suffix)
            except Exception as exc:
                m.status = f"Format error: {exc}"
                m.proposed_name = ""
                continue

            if len(self.media_files) != 1 and idx > 0:
                m.status = self.t("movie_multiple")
                m.proposed_name = ""
                continue

            if new_name in existing_new_names:
                m.status = self.t("duplicate")
            elif (m.path.parent / new_name).exists() and new_name != m.current_name:
                m.status = self.t("target_exists")
            else:
                m.status = self.t("ok")

            existing_new_names.add(new_name)
            m.proposed_name = new_name

        self.after(0, self.refresh_files_tree)
        self.set_status(self.t("movie_preview_done"))

    def build_tv_preview(self):
        if not self.selected_result or self.selected_result.tmdb_id is None:
            raise RuntimeError(self.t("select_result"))

        self.set_status(self.t("loading_tv"))

        client = TmdbClient(self.api_var.get(), self.metadata_language_code())
        tmdb_id = self.selected_result.tmdb_id

        season_hint = self.selected_result.season_hint
        has_absolute_numbering = (
            self.absolute_numbering_var.get()
            and season_hint is None
            and any(m.season is None and m.episode is not None for m in self.media_files)
        )

        explicit_seasons = {
            m.season for m in self.media_files
            if m.season is not None
        }

        if season_hint is not None:
            seasons = [season_hint]
        elif has_absolute_numbering:
            seasons = client.get_regular_seasons(tmdb_id)
        else:
            seasons = sorted(explicit_seasons)

        if not seasons:
            raise RuntimeError(self.t("not_recognized"))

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

            if season_hint is not None and m.season is None and m.episode is not None:
                # A manual /tv/<id>/season/<n> URL means episode numbers in the files
                # belong directly to that TMDb season.
                m.season = season_hint
                title = title_cache.get((m.season, m.episode), "")

            elif has_absolute_numbering and m.season is None and m.episode is not None:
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
                m.status = self.t("not_recognized")
                m.proposed_name = ""
                m.episode_title = ""
                continue

            if not title:
                m.status = self.t("episode_not_found")
                m.proposed_name = ""
                m.episode_title = ""
                continue

            m.episode_title = title

            try:
                new_name = self.make_tv_new_name(m)
            except Exception as exc:
                m.status = f"Format error: {exc}"
                m.proposed_name = ""
                continue

            if new_name in existing_new_names:
                m.status = self.t("duplicate")
            elif (m.path.parent / new_name).exists() and new_name != m.current_name:
                m.status = self.t("target_exists")
            else:
                m.status = self.t("ok")

            existing_new_names.add(new_name)
            m.proposed_name = new_name

        self.after(0, self.refresh_files_tree)
        self.set_status(self.t("preview_done"))

    def make_tv_new_name(self, media_file: MediaFile) -> str:
        if media_file.season is None or media_file.episode is None:
            raise ValueError("Season/Episode missing.")

        safe_title = sanitize_filename(media_file.episode_title)
        safe_series = sanitize_filename(self.series_var.get().strip())

        new_name = self.tv_format_var.get().format(
            series=safe_series,
            season=media_file.season,
            episode=media_file.episode,
            abs_episode=media_file.detected_absolute_episode or media_file.episode,
            title=safe_title,
            ext=media_file.path.suffix,
        )

        return sanitize_filename_keep_extension(new_name, media_file.path.suffix)

    def edit_selected_row(self):
        selected = self.files_tree.selection()

        if len(selected) != 1:
            messagebox.showinfo("Info", self.t("select_one"))
            return

        idx = int(selected[0])
        media_file = self.media_files[idx]

        try:
            default_new_name = self.make_tv_new_name(media_file) if media_file.episode_title else media_file.proposed_name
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
        media_file.status = self.t("ok") if dialog.result["status_ok"] else "Manual"

        if (media_file.path.parent / media_file.proposed_name).exists() and media_file.proposed_name != media_file.current_name:
            media_file.status = self.t("target_exists")

        self.refresh_files_tree()
        self.status_var.set(self.t("row_fixed"))

    def refresh_files_tree(self):
        if not hasattr(self, "files_tree"):
            return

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

        ok_text = self.t("ok")
        targets = [
            self.media_files[i]
            for i in selected
            if self.media_files[i].status == ok_text and self.media_files[i].proposed_name
        ]

        if not targets:
            messagebox.showinfo("Info", self.t("no_valid"))
            return

        msg = self.t("confirm_rename", count=len(targets))

        if not messagebox.askyesno("Confirm", msg):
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
                m.status = "Renamed"
                renamed += 1

            except Exception as exc:
                m.status = f"Error: {exc}"
                errors.append(f"{src.name}: {exc}")

        self.refresh_files_tree()
        self.status_var.set(f"{renamed} renamed. Backup: {backup_path.name}")

        if errors:
            messagebox.showwarning(self.t("partial_errors"), "\n".join(errors[:10]))
        else:
            messagebox.showinfo(self.t("done"), self.t("renamed", count=renamed, path=backup_path))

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
            title=self.t("undo_title"),
            initialdir=initial_dir if Path(initial_dir).exists() else str(Path.home()),
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        )

        if not csv_path:
            return

        csv_file = Path(csv_path)

        try:
            with csv_file.open("r", newline="", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f, delimiter=";")
                rows = list(reader)
        except Exception as exc:
            messagebox.showerror("Error", f"Backup CSV could not be read:\n{exc}")
            return

        if not rows or "old_full_path" not in rows[0] or "new_full_path" not in rows[0]:
            messagebox.showerror("Error", "This CSV does not contain the expected old_full_path and new_full_path columns.")
            return

        if not messagebox.askyesno("Undo", self.t("undo_confirm", count=len(rows))):
            return

        restored = 0
        skipped = []
        errors = []

        for row in reversed(rows):
            old_path = Path(row.get("old_full_path", ""))
            new_path = Path(row.get("new_full_path", ""))

            if not new_path.exists():
                skipped.append(f"Not found: {new_path}")
                continue

            if old_path.exists():
                skipped.append(f"Old name already exists: {old_path}")
                continue

            try:
                new_path.rename(old_path)
                restored += 1
            except Exception as exc:
                errors.append(f"{new_path.name}: {exc}")

        self.status_var.set(self.t("undo_done", count=restored))

        details = []
        if skipped:
            details.append("Skipped:\n" + "\n".join(skipped[:10]))
        if errors:
            details.append("Errors:\n" + "\n".join(errors[:10]))

        if details:
            messagebox.showwarning("Undo", self.t("undo_done", count=restored) + "\n\n" + "\n\n".join(details))
        else:
            messagebox.showinfo("Undo", self.t("undo_done", count=restored))

        if self.folder_var.get().strip():
            self.scan_folder()

    def open_backup_folder(self):
        folder_text = self.folder_var.get().strip()

        if not folder_text:
            messagebox.showinfo("Info", self.t("valid_folder"))
            return

        folder = Path(folder_text) / "_rename_backups"
        folder.mkdir(exist_ok=True)
        os.startfile(folder)

    def set_status(self, msg: str):
        self.after(0, lambda: self.status_var.set(msg))

    def show_error(self, msg: str):
        self.after(0, lambda: messagebox.showerror("Error", msg))
        self.set_status("Error.")


def parse_tmdb_manual_input(value: str) -> Optional[Tuple[str, int, Optional[int]]]:
    value = value.strip()
    if not value:
        return None

    lower = value.lower()

    # Full TMDb URLs:
    # https://www.themoviedb.org/movie/803329-hack-g-u-returner
    # https://www.themoviedb.org/tv/78430-_summer/season/1
    m = re.search(r"themoviedb\.org/(movie|tv)/(\d+)(?:[^\s]*)?", lower)
    if m:
        media_type = m.group(1)
        tmdb_id = int(m.group(2))
        season_hint = None
        sm = re.search(r"/season/(\d+)", lower)
        if media_type == "tv" and sm:
            season_hint = int(sm.group(1))
        return media_type, tmdb_id, season_hint

    # movie:803329, tv:12345 or tv:12345:season:1
    m = re.search(r"^(movie|tv)\s*[:#-]?\s*(\d+)(?:\s*[:#-]?\s*season\s*[:#-]?\s*(\d+))?$", lower)
    if m:
        media_type = m.group(1)
        season_hint = int(m.group(3)) if media_type == "tv" and m.group(3) else None
        return media_type, int(m.group(2)), season_hint

    # /movie/803329 or /tv/78430/season/1
    m = re.search(r"/(movie|tv)/(\d+)", lower)
    if m:
        media_type = m.group(1)
        season_hint = None
        sm = re.search(r"/season/(\d+)", lower)
        if media_type == "tv" and sm:
            season_hint = int(sm.group(1))
        return media_type, int(m.group(2)), season_hint

    # Plain numeric ID is intentionally ambiguous. Use movie:ID or tv:ID.
    return None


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


if __name__ == "__main__":
    app = SeriesRenamerApp()
    app.mainloop()
