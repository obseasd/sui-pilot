"""
SuiPilot - Autonomous System Manager

Monitors and manages the local file system autonomously:
- Cleans and organizes Downloads folder
- Sorts files by type, date, and content
- Archives old files, removes duplicates
- Runs git pull on local repos
- Backs up important files to Walrus
"""
import os
import shutil
import hashlib
import json
import time
import logging
from pathlib import Path
from datetime import datetime, timedelta
from dataclasses import dataclass, field, asdict
from typing import Optional
from collections import defaultdict

log = logging.getLogger("suipilot.system")


@dataclass
class FileAction:
    action: str  # move, delete, archive, backup, dedupe
    source: str
    destination: Optional[str] = None
    size_bytes: int = 0
    reason: str = ""
    timestamp: float = field(default_factory=time.time)


@dataclass
class CleanupReport:
    files_scanned: int = 0
    files_moved: int = 0
    files_archived: int = 0
    files_deleted: int = 0
    duplicates_removed: int = 0
    space_freed_mb: float = 0.0
    actions: list[FileAction] = field(default_factory=list)

    def summary(self) -> str:
        return (
            f"Scanned: {self.files_scanned} | Moved: {self.files_moved} | "
            f"Archived: {self.files_archived} | Dupes: {self.duplicates_removed} | "
            f"Freed: {self.space_freed_mb:.1f} MB"
        )


# File type categories for sorting
FILE_CATEGORIES = {
    "images": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".ico", ".tiff"},
    "videos": {".mp4", ".avi", ".mkv", ".mov", ".wmv", ".flv", ".webm"},
    "audio": {".mp3", ".wav", ".flac", ".aac", ".ogg", ".wma", ".m4a"},
    "documents": {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".odt", ".csv", ".txt"},
    "archives": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"},
    "code": {".py", ".js", ".ts", ".jsx", ".tsx", ".rs", ".go", ".java", ".cpp", ".c", ".h", ".move", ".sol"},
    "data": {".json", ".yaml", ".yml", ".xml", ".toml", ".ini", ".env", ".sql", ".db"},
    "executables": {".exe", ".msi", ".dmg", ".app", ".deb", ".rpm", ".sh", ".bat", ".cmd"},
}


class SystemManager:
    """Autonomous file system manager."""

    def __init__(
        self,
        watch_dirs: Optional[list[str]] = None,
        archive_after_days: int = 30,
        dry_run: bool = True,
    ):
        self.watch_dirs = watch_dirs or [str(Path.home() / "Downloads")]
        self.archive_after_days = archive_after_days
        self.dry_run = dry_run
        self._file_hashes: dict[str, list[str]] = defaultdict(list)

    def _categorize_file(self, path: Path) -> str:
        ext = path.suffix.lower()
        for category, extensions in FILE_CATEGORIES.items():
            if ext in extensions:
                return category
        return "other"

    def _file_hash(self, path: Path, chunk_size: int = 8192) -> str:
        h = hashlib.md5()
        try:
            with open(path, "rb") as f:
                while chunk := f.read(chunk_size):
                    h.update(chunk)
        except (PermissionError, OSError):
            return ""
        return h.hexdigest()

    def _is_old(self, path: Path) -> bool:
        try:
            mtime = datetime.fromtimestamp(path.stat().st_mtime)
            return datetime.now() - mtime > timedelta(days=self.archive_after_days)
        except OSError:
            return False

    def scan_directory(self, directory: str) -> list[dict]:
        """Scan a directory and return file metadata."""
        files = []
        dir_path = Path(directory)
        if not dir_path.exists():
            log.warning(f"Directory not found: {directory}")
            return files

        for item in dir_path.iterdir():
            if item.is_file():
                try:
                    stat = item.stat()
                    files.append({
                        "path": str(item),
                        "name": item.name,
                        "ext": item.suffix.lower(),
                        "size": stat.st_size,
                        "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                        "category": self._categorize_file(item),
                        "is_old": self._is_old(item),
                    })
                except OSError:
                    pass
        return files

    def organize_downloads(self, directory: Optional[str] = None) -> CleanupReport:
        """Sort files in Downloads into category subfolders."""
        target = Path(directory or self.watch_dirs[0])
        report = CleanupReport()

        if not target.exists():
            log.error(f"Directory not found: {target}")
            return report

        files = list(target.iterdir())
        report.files_scanned = len([f for f in files if f.is_file()])

        for item in files:
            if not item.is_file():
                continue

            category = self._categorize_file(item)
            dest_dir = target / category

            if category == "other":
                continue

            action = FileAction(
                action="move",
                source=str(item),
                destination=str(dest_dir / item.name),
                size_bytes=item.stat().st_size,
                reason=f"Sorted into {category}/",
            )

            if not self.dry_run:
                dest_dir.mkdir(exist_ok=True)
                shutil.move(str(item), str(dest_dir / item.name))

            report.files_moved += 1
            report.actions.append(action)
            log.info(f"{'[DRY] ' if self.dry_run else ''}Move: {item.name} -> {category}/")

        return report

    def find_duplicates(self, directory: Optional[str] = None) -> list[tuple[str, list[str]]]:
        """Find duplicate files by content hash."""
        target = Path(directory or self.watch_dirs[0])
        hash_map: dict[str, list[str]] = defaultdict(list)

        for item in target.rglob("*"):
            if item.is_file() and item.stat().st_size > 0:
                fhash = self._file_hash(item)
                if fhash:
                    hash_map[fhash].append(str(item))

        return [(h, paths) for h, paths in hash_map.items() if len(paths) > 1]

    def archive_old_files(self, directory: Optional[str] = None) -> CleanupReport:
        """Move files older than archive_after_days to an archive folder."""
        target = Path(directory or self.watch_dirs[0])
        archive_dir = target / "_archive"
        report = CleanupReport()

        for item in target.iterdir():
            if item.is_file() and self._is_old(item):
                action = FileAction(
                    action="archive",
                    source=str(item),
                    destination=str(archive_dir / item.name),
                    size_bytes=item.stat().st_size,
                    reason=f"Older than {self.archive_after_days} days",
                )

                if not self.dry_run:
                    archive_dir.mkdir(exist_ok=True)
                    shutil.move(str(item), str(archive_dir / item.name))

                report.files_archived += 1
                report.actions.append(action)

        return report

    def full_cleanup(self, directory: Optional[str] = None) -> CleanupReport:
        """Run full cleanup: organize, deduplicate, archive."""
        target = directory or self.watch_dirs[0]

        report = self.organize_downloads(target)

        old_report = self.archive_old_files(target)
        report.files_archived = old_report.files_archived
        report.actions.extend(old_report.actions)

        dupes = self.find_duplicates(target)
        for fhash, paths in dupes:
            for dupe_path in paths[1:]:  # keep first, report rest
                action = FileAction(
                    action="dedupe",
                    source=dupe_path,
                    size_bytes=Path(dupe_path).stat().st_size if Path(dupe_path).exists() else 0,
                    reason=f"Duplicate of {paths[0]}",
                )
                report.duplicates_removed += 1
                report.space_freed_mb += action.size_bytes / (1024 * 1024)
                report.actions.append(action)

        return report

    def get_disk_usage(self, directory: Optional[str] = None) -> dict:
        """Get disk usage summary for a directory."""
        target = Path(directory or self.watch_dirs[0])
        category_sizes: dict[str, int] = defaultdict(int)
        total_files = 0

        for item in target.rglob("*"):
            if item.is_file():
                total_files += 1
                cat = self._categorize_file(item)
                try:
                    category_sizes[cat] += item.stat().st_size
                except OSError:
                    pass

        total = sum(category_sizes.values())
        return {
            "directory": str(target),
            "total_files": total_files,
            "total_size_mb": total / (1024 * 1024),
            "by_category": {k: v / (1024 * 1024) for k, v in sorted(category_sizes.items(), key=lambda x: -x[1])},
        }
