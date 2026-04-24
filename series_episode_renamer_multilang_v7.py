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


APP_TITLE = "Series Episode Renamer – TMDb / AniList v7"
CONFIG_FILE = Path.home() / ".series_episode_renamer_config.json"

VIDEO_EXTENSIONS = {
    ".mkv", ".mp4", ".avi", ".mov", ".wmv", ".m4v", ".ts", ".flv", ".webm"
}

LANGUAGES = {
    "Deutsch (de-DE)": "de-DE",
    "Englisch (en-US)": "en-US",
    "Japanisch (ja-JP)": "ja-JP",
    "Französisch (fr-FR)": "fr-FR",
    "Italienisch (it-IT)": "it-IT",
    "Spanisch (es-ES)": "es-ES",
    "Portugiesisch (pt-PT)": "pt-PT",
}

DATA_SOURCES = [
    "TMDb",
    "AniList Suche + TMDb Episoden",
]

APP_LANGUAGES = {
    "Deutsch": "de",
    "English": "en",
    "Français": "fr",
    "日本語": "ja",
}

TRANSLATIONS = {
    "Series Episode Renamer – TMDb / AniList v7": {
        "en": "Series Episode Renamer – TMDb / AniList v7",
        "fr": "Renommeur d’épisodes – TMDb / AniList v7",
        "ja": "シリーズエピソードリネーム – TMDb / AniList v7",
    },
    "1. Ordner und Serie": {"en": "1. Folder and series", "fr": "1. Dossier et série", "ja": "1. フォルダーとシリーズ"},
    "Ordner:": {"en": "Folder:", "fr": "Dossier :", "ja": "フォルダー:"},
    "Auswählen": {"en": "Browse", "fr": "Choisir", "ja": "選択"},
    "Unterordner scannen": {"en": "Scan subfolders", "fr": "Scanner les sous-dossiers", "ja": "サブフォルダーもスキャン"},
    "Serientitel:": {"en": "Series title:", "fr": "Titre de la série :", "ja": "シリーズ名:"},
    "Suchen": {"en": "Search", "fr": "Rechercher", "ja": "検索"},
    "Titel aus Ordner übernehmen": {"en": "Use folder name as title", "fr": "Utiliser le nom du dossier", "ja": "フォルダー名をタイトルに使用"},
    "Quelle:": {"en": "Source:", "fr": "Source :", "ja": "データ元:"},
    "Jahr optional:": {"en": "Year optional:", "fr": "Année optionnelle :", "ja": "年（任意）:"},
    "Sprache:": {"en": "Metadata language:", "fr": "Langue des données :", "ja": "メタデータ言語:"},
    "App-Sprache:": {"en": "App language:", "fr": "Langue de l’app :", "ja": "アプリ言語:"},
    "Season erzwingen optional:": {"en": "Force season optional:", "fr": "Forcer la saison :", "ja": "シーズン指定（任意）:"},
    "TMDb API Key oder Read Access Token:": {"en": "TMDb API key or read access token:", "fr": "Clé API TMDb ou Read Access Token :", "ja": "TMDb APIキーまたはRead Access Token:"},
    "Dateien scannen": {"en": "Scan files", "fr": "Scanner les fichiers", "ja": "ファイルをスキャン"},
    "Config speichern": {"en": "Save config", "fr": "Enregistrer config", "ja": "設定を保存"},
    "Rename-Format:": {"en": "Rename format:", "fr": "Format de renommage :", "ja": "リネーム形式:"},
    "Anime/absolute Nummerierung automatisch auf TMDb-Seasons mappen": {
        "en": "Automatically map anime/absolute numbering to TMDb seasons",
        "fr": "Mapper automatiquement la numérotation anime/absolue vers les saisons TMDb",
        "ja": "アニメ/絶対話数をTMDbシーズンへ自動変換",
    },
    "Hinweis: AniList ist nur Suchhilfe. Episodentitel und Rename-Daten kommen von TMDb.": {
        "en": "Note: AniList is only a search helper. Episode titles and rename data come from TMDb.",
        "fr": "Remarque : AniList sert uniquement d’aide à la recherche. Les titres d’épisodes et les données de renommage viennent de TMDb.",
        "ja": "注: AniListは検索補助のみです。エピソードタイトルとリネーム情報はTMDbから取得します。",
    },
    "2. Suchresultate": {"en": "2. Search results", "fr": "2. Résultats de recherche", "ja": "2. 検索結果"},
    "Quelle": {"en": "Source", "fr": "Source", "ja": "データ元"},
    "ID": {"en": "ID", "fr": "ID", "ja": "ID"},
    "Name": {"en": "Name", "fr": "Nom", "ja": "名前"},
    "Jahr": {"en": "Year", "fr": "Année", "ja": "年"},
    "Folgen": {"en": "Episodes", "fr": "Épisodes", "ja": "話数"},
    "Original": {"en": "Original", "fr": "Original", "ja": "原題"},
    "3. Vorschau vor dem Umbenennen": {"en": "3. Preview before renaming", "fr": "3. Aperçu avant renommage", "ja": "3. リネーム前プレビュー"},
    "Aktueller Dateiname": {"en": "Current filename", "fr": "Nom actuel", "ja": "現在のファイル名"},
    "Erkannt": {"en": "Detected", "fr": "Détecté", "ja": "検出"},
    "Folgentitel": {"en": "Episode title", "fr": "Titre de l’épisode", "ja": "エピソードタイトル"},
    "Neuer Dateiname": {"en": "New filename", "fr": "Nouveau nom", "ja": "新しいファイル名"},
    "Status": {"en": "Status", "fr": "Statut", "ja": "状態"},
    "Folgentitel laden + Vorschau erstellen": {
        "en": "Load episode titles + create preview",
        "fr": "Charger les titres + créer l’aperçu",
        "ja": "タイトル取得 + プレビュー作成",
    },
    "Ausgewählte Zeile bearbeiten": {"en": "Edit selected row", "fr": "Modifier la ligne sélectionnée", "ja": "選択行を編集"},
    "Ausgewählte umbenennen": {"en": "Rename selected", "fr": "Renommer la sélection", "ja": "選択項目をリネーム"},
    "Alle gültigen umbenennen": {"en": "Rename all valid", "fr": "Renommer tous les valides", "ja": "有効な項目をすべてリネーム"},
    "Rename rückgängig...": {"en": "Undo rename...", "fr": "Annuler le renommage...", "ja": "リネームを元に戻す..."},
    "Backup-CSV öffnen": {"en": "Open backup CSV folder", "fr": "Ouvrir le dossier CSV backup", "ja": "バックアップCSVフォルダーを開く"},
    "Bereit.": {"en": "Ready.", "fr": "Prêt.", "ja": "準備完了。"},
    "Zeile manuell korrigieren": {"en": "Edit row manually", "fr": "Corriger la ligne manuellement", "ja": "行を手動編集"},
    "Aktueller Dateiname:": {"en": "Current filename:", "fr": "Nom actuel :", "ja": "現在のファイル名:"},
    "Season:": {"en": "Season:", "fr": "Saison :", "ja": "シーズン:"},
    "Episode:": {"en": "Episode:", "fr": "Épisode :", "ja": "エピソード:"},
    "Folgentitel:": {"en": "Episode title:", "fr": "Titre de l’épisode :", "ja": "エピソードタイトル:"},
    "Neuer Dateiname:": {"en": "New filename:", "fr": "Nouveau nom :", "ja": "新しいファイル名:"},
    "Status auf OK setzen": {"en": "Set status to OK", "fr": "Mettre le statut sur OK", "ja": "状態をOKにする"},
    "Abbrechen": {"en": "Cancel", "fr": "Annuler", "ja": "キャンセル"},
    "Übernehmen": {"en": "Apply", "fr": "Appliquer", "ja": "適用"},
    "Fehler": {"en": "Error", "fr": "Erreur", "ja": "エラー"},
    "Auswahl": {"en": "Selection", "fr": "Sélection", "ja": "選択"},
    "Keine gültigen Dateien": {"en": "No valid files", "fr": "Aucun fichier valide", "ja": "有効なファイルなし"},
    "Rename bestätigen": {"en": "Confirm rename", "fr": "Confirmer le renommage", "ja": "リネーム確認"},
    "Teilweise Fehler": {"en": "Partial errors", "fr": "Erreurs partielles", "ja": "一部エラー"},
    "Fertig": {"en": "Done", "fr": "Terminé", "ja": "完了"},
    "Kein Ordner": {"en": "No folder", "fr": "Aucun dossier", "ja": "フォルダーなし"},
    "Undo abgeschlossen": {"en": "Undo completed", "fr": "Annulation terminée", "ja": "元に戻しました"},
    "Undo teilweise abgeschlossen": {"en": "Undo partially completed", "fr": "Annulation partiellement terminée", "ja": "一部のみ元に戻しました"},
    "Config gespeichert.": {"en": "Config saved.", "fr": "Configuration enregistrée.", "ja": "設定を保存しました。"},
}
TRANSLATIONS.update({'Config konnte nicht gespeichert werden:': {'en': 'Config could not be saved:', 'fr': 'La configuration n’a pas pu être enregistrée :', 'ja': '設定を保存できませんでした:'}, 'Bitte einen gültigen Ordner auswählen.': {'en': 'Please select a valid folder.', 'fr': 'Veuillez sélectionner un dossier valide.', 'ja': '有効なフォルダーを選択してください。'}, 'Bitte Serientitel eingeben.': {'en': 'Please enter a series title.', 'fr': 'Veuillez saisir un titre de série.', 'ja': 'シリーズ名を入力してください。'}, 'Suche über {source}...': {'en': 'Searching via {source}...', 'fr': 'Recherche via {source}...', 'ja': '{source}で検索中...'}, '{count} Resultate gefunden.': {'en': '{count} results found.', 'fr': '{count} résultats trouvés.', 'ja': '{count}件見つかりました。'}, 'Bitte zuerst eine Serie aus den Suchresultaten auswählen.': {'en': 'Please select a series from the search results first.', 'fr': 'Veuillez d’abord sélectionner une série dans les résultats.', 'ja': 'まず検索結果からシリーズを選択してください。'}, 'Keine Videodateien gefunden.': {'en': 'No video files found.', 'fr': 'Aucun fichier vidéo trouvé.', 'ja': '動画ファイルが見つかりません。'}, 'Lade Folgentitel von TMDb...': {'en': 'Loading episode titles from TMDb...', 'fr': 'Chargement des titres d’épisodes depuis TMDb...', 'ja': 'TMDbからエピソードタイトルを取得中...'}, 'Kein TMDb-Treffer ausgewählt.': {'en': 'No TMDb result selected.', 'fr': 'Aucun résultat TMDb sélectionné.', 'ja': 'TMDbの結果が選択されていません。'}, 'S/E nicht erkannt': {'en': 'S/E not detected', 'fr': 'S/E non détecté', 'ja': 'S/E未検出'}, 'Folgentitel nicht gefunden': {'en': 'Episode title not found', 'fr': 'Titre d’épisode introuvable', 'ja': 'タイトル未検出'}, 'Doppelter Zielname': {'en': 'Duplicate target name', 'fr': 'Nom cible en double', 'ja': '重複した出力名'}, 'Zieldatei existiert bereits': {'en': 'Target file already exists', 'fr': 'Le fichier cible existe déjà', 'ja': '出力ファイルが既に存在'}, 'Vorschau erstellt. Bitte prüfen, dann Rename bestätigen.': {'en': 'Preview created. Please check it, then confirm rename.', 'fr': 'Aperçu créé. Veuillez vérifier puis confirmer le renommage.', 'ja': 'プレビューを作成しました。確認後、リネームを実行してください。'}, 'Bitte genau eine Zeile auswählen.': {'en': 'Please select exactly one row.', 'fr': 'Veuillez sélectionner exactement une ligne.', 'ja': '1行だけ選択してください。'}, 'Manuell geändert': {'en': 'Manually changed', 'fr': 'Modifié manuellement', 'ja': '手動変更'}, 'Zeile manuell korrigiert.': {'en': 'Row manually corrected.', 'fr': 'Ligne corrigée manuellement.', 'ja': '行を手動修正しました。'}, 'Es gibt keine ausgewählten/gültigen Dateien mit Status OK.': {'en': 'There are no selected/valid files with status OK.', 'fr': 'Aucun fichier sélectionné/valide avec le statut OK.', 'ja': '選択された/有効なOK状態のファイルがありません。'}, '{count} Dateien wurden umbenannt.': {'en': '{count} files were renamed.', 'fr': '{count} fichiers ont été renommés.', 'ja': '{count}個のファイルをリネームしました。'}, 'Backup-CSV konnte nicht gelesen werden:': {'en': 'Backup CSV could not be read:', 'fr': 'Le CSV de sauvegarde n’a pas pu être lu :', 'ja': 'バックアップCSVを読み込めませんでした:'}, 'Diese CSV enthält nicht die erwarteten Spalten old_full_path und new_full_path.': {'en': 'This CSV does not contain the expected columns old_full_path and new_full_path.', 'fr': 'Ce CSV ne contient pas les colonnes attendues old_full_path et new_full_path.', 'ja': 'このCSVには必要な old_full_path と new_full_path 列がありません。'}, 'Rename rückgängig machen': {'en': 'Undo rename', 'fr': 'Annuler le renommage', 'ja': 'リネームを元に戻す'}, 'Bitte zuerst einen Ordner auswählen.': {'en': 'Please select a folder first.', 'fr': 'Veuillez d’abord sélectionner un dossier.', 'ja': 'まずフォルダーを選択してください。'}, 'Fehler.': {'en': 'Error.', 'fr': 'Erreur.', 'ja': 'エラー。'}})
TRANSLATIONS.update({'Season und Episode müssen Zahlen sein oder leer bleiben.': {'en': 'Season and episode must be numbers or empty.', 'fr': 'La saison et l’épisode doivent être des nombres ou rester vides.', 'ja': 'シーズンとエピソードは数字、または空欄にしてください。'}, 'Neuer Dateiname darf nicht leer sein.': {'en': 'New filename must not be empty.', 'fr': 'Le nouveau nom de fichier ne peut pas être vide.', 'ja': '新しいファイル名は空にできません。'}})
TRANSLATIONS.update({'Ordner mit Serienfolgen auswählen': {'en': 'Select folder with series episodes', 'fr': 'Sélectionner le dossier avec les épisodes', 'ja': 'シリーズ動画フォルダーを選択'}, '{count} Videodateien gefunden.': {'en': '{count} video files found.', 'fr': '{count} fichiers vidéo trouvés.', 'ja': '{count}個の動画ファイルが見つかりました。'}, 'AniList ist nur als Suchhilfe eingebaut. Für Folgentitel bitte danach Quelle TMDb wählen und den passenden TMDb-Treffer auswählen.': {'en': 'AniList is only included as a search helper. For episode titles, select source TMDb afterwards and choose the matching TMDb result.', 'fr': 'AniList sert uniquement d’aide à la recherche. Pour les titres d’épisodes, sélectionnez ensuite la source TMDb et choisissez le résultat TMDb correspondant.', 'ja': 'AniListは検索補助のみです。エピソードタイトルには、その後TMDbを選択し、一致するTMDb結果を選んでください。'}, 'Keine Season erkannt. Bei Anime/absoluter Nummerierung Season-Feld leer lassen und die Option für absolute Nummerierung aktivieren.': {'en': 'No season detected. For anime/absolute numbering, leave the season field empty and enable absolute numbering.', 'fr': 'Aucune saison détectée. Pour les anime/numérotations absolues, laissez le champ saison vide et activez l’option correspondante.', 'ja': 'シーズンが検出されません。アニメ/絶対話数ではシーズン欄を空にし、絶対話数オプションを有効にしてください。'}, '{count} Datei(en) wirklich umbenennen?\n\nVorher bitte die Vorschau prüfen.': {'en': 'Really rename {count} file(s)?\n\nPlease check the preview first.', 'fr': 'Renommer vraiment {count} fichier(s) ?\n\nVeuillez d’abord vérifier l’aperçu.', 'ja': '{count}個のファイルを本当にリネームしますか？\n\n先にプレビューを確認してください。'}, 'Backup-CSV zum Rückgängig machen auswählen': {'en': 'Select backup CSV for undo', 'fr': 'Sélectionner le CSV de sauvegarde pour annuler', 'ja': '元に戻すためのバックアップCSVを選択'}, '{count} Rename-Einträge aus dieser Backup-CSV rückgängig machen?\n\nDabei werden vorhandene neue Dateinamen zurück auf die alten Dateinamen gesetzt.': {'en': 'Undo {count} rename entries from this backup CSV?\n\nExisting new filenames will be renamed back to their old filenames.', 'fr': 'Annuler {count} entrées de renommage depuis ce CSV ?\n\nLes nouveaux noms existants seront renommés vers les anciens noms.', 'ja': 'このバックアップCSVから{count}件のリネームを元に戻しますか？\n\n現在の新しいファイル名を古いファイル名に戻します。'}, 'Übersprungen:': {'en': 'Skipped:', 'fr': 'Ignoré :', 'ja': 'スキップ:'}, '{count} Datei(en) wiederhergestellt.': {'en': '{count} file(s) restored.', 'fr': '{count} fichier(s) restauré(s).', 'ja': '{count}個のファイルを復元しました。'}, '{count} Datei(en) wurden wiederhergestellt.': {'en': '{count} file(s) were restored.', 'fr': '{count} fichier(s) ont été restauré(s).', 'ja': '{count}個のファイルを復元しました。'}})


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

        # Fallback auf Englisch, falls in der gewählten Sprache einzelne Titel leer sind.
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


class EditRowDialog(tk.Toplevel):
    def __init__(self, parent, media_file: MediaFile, default_new_name: str):
        super().__init__(parent)
        self.title(parent.tr("Zeile manuell korrigieren"))
        self.resizable(False, False)
        self.result = None
        self.parent_app = parent

        self.season_var = tk.StringVar(value="" if media_file.season is None else str(media_file.season))
        self.episode_var = tk.StringVar(value="" if media_file.episode is None else str(media_file.episode))
        self.title_var = tk.StringVar(value=media_file.episode_title)
        self.new_name_var = tk.StringVar(value=media_file.proposed_name or default_new_name)
        self.status_ok_var = tk.BooleanVar(value=True)

        frame = ttk.Frame(self, padding=12)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text=parent.tr("Aktueller Dateiname:")).grid(row=0, column=0, sticky="w")
        ttk.Label(frame, text=media_file.current_name, width=85).grid(row=0, column=1, sticky="w", padx=8)

        ttk.Label(frame, text=parent.tr("Season:")).grid(row=1, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(frame, textvariable=self.season_var, width=10).grid(row=1, column=1, sticky="w", padx=8, pady=(8, 0))

        ttk.Label(frame, text=parent.tr("Episode:")).grid(row=2, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(frame, textvariable=self.episode_var, width=10).grid(row=2, column=1, sticky="w", padx=8, pady=(8, 0))

        ttk.Label(frame, text=parent.tr("Folgentitel:")).grid(row=3, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(frame, textvariable=self.title_var, width=90).grid(row=3, column=1, sticky="ew", padx=8, pady=(8, 0))

        ttk.Label(frame, text=parent.tr("Neuer Dateiname:")).grid(row=4, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(frame, textvariable=self.new_name_var, width=90).grid(row=4, column=1, sticky="ew", padx=8, pady=(8, 0))

        ttk.Checkbutton(frame, text=parent.tr("Status auf OK setzen"), variable=self.status_ok_var).grid(
            row=5, column=1, sticky="w", padx=8, pady=(8, 0)
        )

        buttons = ttk.Frame(frame)
        buttons.grid(row=6, column=0, columnspan=2, sticky="e", pady=(14, 0))

        ttk.Button(buttons, text=parent.tr("Abbrechen"), command=self.cancel).pack(side="right")
        ttk.Button(buttons, text=parent.tr("Übernehmen"), command=self.ok).pack(side="right", padx=(0, 8))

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
            messagebox.showerror(self.parent_app.tr("Fehler"), self.parent_app.tr("Season und Episode müssen Zahlen sein oder leer bleiben."), parent=self)
            return

        title = self.title_var.get().strip()
        new_name = self.new_name_var.get().strip()

        if not new_name:
            messagebox.showerror(self.parent_app.tr("Fehler"), self.parent_app.tr("Neuer Dateiname darf nicht leer sein."), parent=self)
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
        self.geometry("1500x870")
        self.minsize(1250, 740)

        self.folder_var = tk.StringVar()
        self.series_var = tk.StringVar()
        self.year_var = tk.StringVar()
        self.season_override_var = tk.StringVar()
        self.api_var = tk.StringVar()
        self.format_var = tk.StringVar(value="{series} - S{season:02d}E{episode:02d} - {title}{ext}")

        self.language_label_var = tk.StringVar(value="Deutsch (de-DE)")
        self.data_source_var = tk.StringVar(value="TMDb")
        self.app_language_var = tk.StringVar(value="Deutsch")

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

    def current_app_language_code(self) -> str:
        return APP_LANGUAGES.get(self.app_language_var.get(), "de")

    def tr(self, text: str) -> str:
        lang = self.current_app_language_code()
        if lang == "de":
            return text
        return TRANSLATIONS.get(text, {}).get(lang, text)

    def trf(self, text: str, *args, **kwargs) -> str:
        return self.tr(text).format(*args, **kwargs)

    def on_app_language_change(self, _event=None):
        self.title(self.tr(APP_TITLE))
        for child in list(self.winfo_children()):
            child.destroy()
        self.build_ui()

    def load_config(self):
        if not CONFIG_FILE.exists():
            return

        try:
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))

            self.api_var.set(data.get("tmdb_api", data.get("api", "")))

            language_code = data.get("language", "de-DE")
            label = next((name for name, code in LANGUAGES.items() if code == language_code), "Deutsch (de-DE)")
            self.language_label_var.set(label)

            self.format_var.set(data.get("format", "{series} - S{season:02d}E{episode:02d} - {title}{ext}"))
            self.absolute_numbering_var.set(bool(data.get("absolute_numbering", True)))
            self.data_source_var.set(data.get("data_source", "TMDb"))
            self.app_language_var.set(data.get("app_language", "Deutsch"))
        except Exception:
            pass

    def save_config(self):
        data = {
            "tmdb_api": self.api_var.get().strip(),
            "language": self.current_language_code(),
            "format": self.format_var.get().strip(),
            "absolute_numbering": self.absolute_numbering_var.get(),
            "data_source": self.data_source_var.get(),
            "app_language": self.app_language_var.get(),
        }

        try:
            CONFIG_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
            self.status_var.set(self.tr("Config gespeichert."))
        except Exception as exc:
            messagebox.showerror(self.tr("Fehler"), self.tr("Config konnte nicht gespeichert werden:") + f"\n{exc}")

    def build_ui(self):
        self.title(self.tr(APP_TITLE))
        root = ttk.Frame(self, padding=10)
        root.pack(fill="both", expand=True)

        top = ttk.LabelFrame(root, text=self.tr("1. Ordner und Serie"), padding=10)
        top.pack(fill="x")

        ttk.Label(top, text=self.tr("Ordner:")).grid(row=0, column=0, sticky="w")
        ttk.Entry(top, textvariable=self.folder_var).grid(row=0, column=1, sticky="ew", padx=6)
        ttk.Button(top, text=self.tr("Auswählen"), command=self.choose_folder).grid(row=0, column=2)
        ttk.Checkbutton(top, text=self.tr("Unterordner scannen"), variable=self.recursive_var).grid(row=0, column=3, padx=8, sticky="w")

        ttk.Label(top, text=self.tr("Serientitel:")).grid(row=1, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(top, textvariable=self.series_var).grid(row=1, column=1, sticky="ew", padx=6, pady=(8, 0))
        ttk.Button(top, text=self.tr("Suchen"), command=self.search_threaded).grid(row=1, column=2, pady=(8, 0))
        ttk.Checkbutton(top, text=self.tr("Titel aus Ordner übernehmen"), variable=self.use_folder_as_title_var).grid(row=1, column=3, padx=8, pady=(8, 0), sticky="w")

        ttk.Label(top, text=self.tr("Quelle:")).grid(row=2, column=0, sticky="w", pady=(8, 0))
        source_box = ttk.Combobox(top, textvariable=self.data_source_var, values=DATA_SOURCES, width=32, state="readonly")
        source_box.grid(row=2, column=1, sticky="w", padx=6, pady=(8, 0))

        ttk.Label(top, text=self.tr("Jahr optional:")).grid(row=2, column=1, sticky="w", padx=(280, 0), pady=(8, 0))
        ttk.Entry(top, textvariable=self.year_var, width=10).grid(row=2, column=1, sticky="w", padx=(370, 0), pady=(8, 0))

        ttk.Label(top, text=self.tr("Sprache:")).grid(row=2, column=1, sticky="w", padx=(460, 0), pady=(8, 0))
        lang_box = ttk.Combobox(top, textvariable=self.language_label_var, values=list(LANGUAGES.keys()), width=20, state="readonly")
        lang_box.grid(row=2, column=1, sticky="w", padx=(520, 0), pady=(8, 0))

        ttk.Label(top, text=self.tr("App-Sprache:")).grid(row=7, column=0, sticky="w", pady=(8, 0))
        app_lang_box = ttk.Combobox(top, textvariable=self.app_language_var, values=list(APP_LANGUAGES.keys()), width=20, state="readonly")
        app_lang_box.grid(row=7, column=1, sticky="w", padx=6, pady=(8, 0))
        app_lang_box.bind("<<ComboboxSelected>>", self.on_app_language_change)

        ttk.Label(top, text=self.tr("Season erzwingen optional:")).grid(row=2, column=2, sticky="e", pady=(8, 0))
        ttk.Entry(top, textvariable=self.season_override_var, width=8).grid(row=2, column=3, sticky="w", padx=8, pady=(8, 0))

        ttk.Label(top, text=self.tr("TMDb API Key oder Read Access Token:")).grid(row=3, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(top, textvariable=self.api_var, show="*").grid(row=3, column=1, sticky="ew", padx=6, pady=(8, 0))
        ttk.Button(top, text=self.tr("Dateien scannen"), command=self.scan_folder).grid(row=3, column=2, pady=(8, 0))
        ttk.Button(top, text=self.tr("Config speichern"), command=self.save_config).grid(row=3, column=3, sticky="w", pady=(8, 0))

        ttk.Label(top, text=self.tr("Rename-Format:")).grid(row=4, column=0, sticky="w", pady=(8, 0))
        ttk.Entry(top, textvariable=self.format_var).grid(row=4, column=1, columnspan=3, sticky="ew", padx=6, pady=(8, 0))

        ttk.Checkbutton(
            top,
            text=self.tr("Anime/absolute Nummerierung automatisch auf TMDb-Seasons mappen"),
            variable=self.absolute_numbering_var,
        ).grid(row=5, column=1, columnspan=3, sticky="w", padx=6, pady=(8, 0))

        ttk.Label(
            top,
            text=self.tr("Hinweis: AniList ist nur Suchhilfe. Episodentitel und Rename-Daten kommen von TMDb."),
        ).grid(row=6, column=1, columnspan=3, sticky="w", padx=6, pady=(4, 0))

        top.columnconfigure(1, weight=1)

        middle = ttk.PanedWindow(root, orient="horizontal")
        middle.pack(fill="both", expand=True, pady=10)

        shows_frame = ttk.LabelFrame(middle, text=self.tr("2. Suchresultate"), padding=8)
        middle.add(shows_frame, weight=1)

        self.results_tree = ttk.Treeview(
            shows_frame,
            columns=("provider", "id", "name", "year", "episodes", "original"),
            show="headings",
            height=10,
        )
        self.results_tree.heading("provider", text=self.tr("Quelle"))
        self.results_tree.heading("id", text=self.tr("ID"))
        self.results_tree.heading("name", text=self.tr("Name"))
        self.results_tree.heading("year", text=self.tr("Jahr"))
        self.results_tree.heading("episodes", text=self.tr("Folgen"))
        self.results_tree.heading("original", text=self.tr("Original"))

        self.results_tree.column("provider", width=75, anchor="center")
        self.results_tree.column("id", width=80, anchor="center")
        self.results_tree.column("name", width=220)
        self.results_tree.column("year", width=60, anchor="center")
        self.results_tree.column("episodes", width=60, anchor="center")
        self.results_tree.column("original", width=220)

        self.results_tree.pack(fill="both", expand=True)
        self.results_tree.bind("<<TreeviewSelect>>", self.on_result_select)

        files_frame = ttk.LabelFrame(middle, text=self.tr("3. Vorschau vor dem Umbenennen"), padding=8)
        middle.add(files_frame, weight=3)

        columns = ("old", "detected", "season", "episode", "title", "new", "status")
        self.files_tree = ttk.Treeview(files_frame, columns=columns, show="headings", selectmode="extended")

        for col, text, width in [
            ("old", "Aktueller Dateiname", 280),
            ("detected", "Erkannt", 90),
            ("season", "S", 45),
            ("episode", "E", 45),
            ("title", "Folgentitel", 240),
            ("new", "Neuer Dateiname", 430),
            ("status", "Status", 180),
        ]:
            self.files_tree.heading(col, text=text)
            self.files_tree.column(col, width=width, anchor="w")

        self.files_tree.pack(fill="both", expand=True)
        self.files_tree.bind("<Double-1>", lambda _e: self.edit_selected_row())

        bottom = ttk.Frame(root)
        bottom.pack(fill="x")

        ttk.Button(bottom, text=self.tr("Folgentitel laden + Vorschau erstellen"), command=self.build_preview_threaded).pack(side="left")
        ttk.Button(bottom, text=self.tr("Ausgewählte Zeile bearbeiten"), command=self.edit_selected_row).pack(side="left", padx=(8, 0))
        ttk.Button(bottom, text=self.tr("Ausgewählte umbenennen"), command=lambda: self.rename_files(selected_only=True)).pack(side="left", padx=(8, 0))
        ttk.Button(bottom, text=self.tr("Alle gültigen umbenennen"), command=lambda: self.rename_files(selected_only=False)).pack(side="left", padx=(8, 0))
        ttk.Button(bottom, text=self.tr("Rename rückgängig..."), command=self.undo_from_backup_csv).pack(side="left", padx=(8, 0))
        ttk.Button(bottom, text=self.tr("Backup-CSV öffnen"), command=self.open_backup_folder).pack(side="left", padx=(8, 0))

        self.status_var = tk.StringVar(value=self.tr("Bereit."))
        ttk.Label(bottom, textvariable=self.status_var).pack(side="right")

    def choose_folder(self):
        folder = filedialog.askdirectory(title=self.tr("Ordner mit Serienfolgen auswählen"))
        if not folder:
            return

        self.folder_var.set(folder)

        if self.use_folder_as_title_var.get():
            self.series_var.set(Path(folder).name.replace(".", " ").replace("_", " ").strip())

    def scan_folder(self):
        folder = Path(self.folder_var.get().strip())

        if not folder.exists() or not folder.is_dir():
            messagebox.showerror(self.tr("Fehler"), self.tr("Bitte einen gültigen Ordner auswählen."))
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
        self.status_var.set(self.tr("{count} Videodateien gefunden.").format(count=len(self.media_files)))

    def search_threaded(self):
        threading.Thread(target=self.search, daemon=True).start()

    def search(self):
        try:
            query = self.series_var.get().strip()
            if not query:
                raise RuntimeError(self.tr("Bitte Serientitel eingeben."))

            source = self.data_source_var.get()
            self.set_status(self.tr("Suche über {source}...").format(source=source))

            if source == "TMDb":
                client = TmdbClient(self.api_var.get(), self.current_language_code())
                results = client.search_tv(query, self.year_var.get())
            else:
                results = AniListClient().search_anime(query)

            self.after(0, lambda: self.fill_results(results))
            self.set_status(self.tr("{count} Resultate gefunden.").format(count=len(results)))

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
                raise RuntimeError(self.tr("Bitte zuerst eine Serie aus den Suchresultaten auswählen."))

            if self.selected_result.provider != "TMDb":
                raise RuntimeError(self.tr("AniList ist nur als Suchhilfe eingebaut. Für Folgentitel bitte danach Quelle TMDb wählen und den passenden TMDb-Treffer auswählen."))

            if not self.media_files:
                self.scan_folder()
                if not self.media_files:
                    raise RuntimeError(self.tr("Keine Videodateien gefunden."))

            self.set_status(self.tr("Lade Folgentitel von TMDb..."))

            client = TmdbClient(self.api_var.get(), self.current_language_code())
            tmdb_id = self.selected_result.tmdb_id

            if tmdb_id is None:
                raise RuntimeError(self.tr("Kein TMDb-Treffer ausgewählt."))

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
                raise RuntimeError(self.tr("Keine Season erkannt. Bei Anime/absoluter Nummerierung Season-Feld leer lassen und die Option für absolute Nummerierung aktivieren."))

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
                    m.status = self.tr("S/E nicht erkannt")
                    m.proposed_name = ""
                    m.episode_title = ""
                    continue

                if not title:
                    m.status = self.tr("Folgentitel nicht gefunden")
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
                    m.status = self.tr("Doppelter Zielname")
                elif (m.path.parent / new_name).exists() and new_name != m.current_name:
                    m.status = self.tr("Zieldatei existiert bereits")
                else:
                    m.status = "OK"

                existing_new_names.add(new_name)
                m.proposed_name = new_name

            self.after(0, self.refresh_files_tree)
            self.set_status(self.tr("Vorschau erstellt. Bitte prüfen, dann Rename bestätigen."))

        except Exception as exc:
            self.show_error(str(exc))

    def make_new_name(self, media_file: MediaFile) -> str:
        if media_file.season is None or media_file.episode is None:
            raise ValueError("Season/Episode fehlt.")

        safe_title = sanitize_filename(media_file.episode_title)
        safe_series = sanitize_filename(self.series_var.get().strip())

        new_name = self.format_var.get().format(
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
            messagebox.showinfo(self.tr("Auswahl"), self.tr("Bitte genau eine Zeile auswählen."))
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
        media_file.status = "OK" if dialog.result["status_ok"] else self.tr("Manuell geändert")

        if (media_file.path.parent / media_file.proposed_name).exists() and media_file.proposed_name != media_file.current_name:
            media_file.status = "Zieldatei existiert bereits"

        self.refresh_files_tree()
        self.status_var.set(self.tr("Zeile manuell korrigiert."))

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
            messagebox.showinfo(self.tr("Keine gültigen Dateien"), self.tr("Es gibt keine ausgewählten/gültigen Dateien mit Status OK."))
            return

        msg = self.tr("{count} Datei(en) wirklich umbenennen?\n\nVorher bitte die Vorschau prüfen.").format(count=len(targets))

        if not messagebox.askyesno(self.tr("Rename bestätigen"), msg):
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
            messagebox.showwarning(self.tr("Teilweise Fehler"), "\n".join(errors[:10]))
        else:
            messagebox.showinfo(self.tr("Fertig"), self.tr("{count} Dateien wurden umbenannt.").format(count=renamed) + f"\nBackup-CSV:\n{backup_path}")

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
            title=self.tr("Backup-CSV zum Rückgängig machen auswählen"),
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
            messagebox.showerror(self.tr("Fehler"), self.tr("Backup-CSV konnte nicht gelesen werden:") + f"\n{exc}")
            return

        if not rows or "old_full_path" not in rows[0] or "new_full_path" not in rows[0]:
            messagebox.showerror(self.tr("Fehler"), self.tr("Diese CSV enthält nicht die erwarteten Spalten old_full_path und new_full_path."))
            return

        msg = self.tr("{count} Rename-Einträge aus dieser Backup-CSV rückgängig machen?\n\nDabei werden vorhandene neue Dateinamen zurück auf die alten Dateinamen gesetzt.").format(count=len(rows))

        if not messagebox.askyesno(self.tr("Rename rückgängig machen"), msg):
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
            details.append(self.tr("Übersprungen:") + "\n" + "\n".join(skipped[:10]))
        if errors:
            details.append(self.tr("Fehler") + ":\n" + "\n".join(errors[:10]))

        if details:
            messagebox.showwarning(
                self.tr("Undo teilweise abgeschlossen"),
                self.tr("{count} Datei(en) wiederhergestellt.").format(count=restored) + "\n\n" + "\n\n".join(details),
            )
        else:
            messagebox.showinfo(self.tr("Undo abgeschlossen"), self.tr("{count} Datei(en) wurden wiederhergestellt.").format(count=restored))

        if self.folder_var.get().strip():
            self.scan_folder()

    def open_backup_folder(self):
        folder_text = self.folder_var.get().strip()

        if not folder_text:
            messagebox.showinfo(self.tr("Kein Ordner"), self.tr("Bitte zuerst einen Ordner auswählen."))
            return

        folder = Path(folder_text) / "_rename_backups"
        folder.mkdir(exist_ok=True)
        os.startfile(folder)

    def set_status(self, msg: str):
        self.after(0, lambda: self.status_var.set(msg))

    def show_error(self, msg: str):
        self.after(0, lambda: messagebox.showerror(self.tr("Fehler"), msg))
        self.set_status(self.tr("Fehler."))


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
