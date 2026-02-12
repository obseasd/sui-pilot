"""Tests for SuiPilot system manager."""
import sys, os, tempfile, shutil
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from system_manager import SystemManager, CleanupReport


def _make_temp_dir_with_files():
    """Create a temp directory with test files."""
    tmp = tempfile.mkdtemp(prefix="suipilot_test_")
    (Path(tmp) / "photo.jpg").write_bytes(b"fake jpg data")
    (Path(tmp) / "report.pdf").write_bytes(b"fake pdf data")
    (Path(tmp) / "code.py").write_text("print('hello')")
    (Path(tmp) / "video.mp4").write_bytes(b"fake video data")
    (Path(tmp) / "archive.zip").write_bytes(b"fake zip data")
    (Path(tmp) / "notes.txt").write_text("some notes")
    (Path(tmp) / "data.json").write_text('{"key": "value"}')
    (Path(tmp) / "random.xyz").write_bytes(b"unknown file type")
    return tmp


def test_categorize_files():
    sm = SystemManager(dry_run=True)
    assert sm._categorize_file(Path("test.jpg")) == "images"
    assert sm._categorize_file(Path("test.mp4")) == "videos"
    assert sm._categorize_file(Path("test.py")) == "code"
    assert sm._categorize_file(Path("test.pdf")) == "documents"
    assert sm._categorize_file(Path("test.zip")) == "archives"
    assert sm._categorize_file(Path("test.json")) == "data"
    assert sm._categorize_file(Path("test.xyz")) == "other"


def test_scan_directory():
    tmp = _make_temp_dir_with_files()
    try:
        sm = SystemManager(dry_run=True)
        files = sm.scan_directory(tmp)
        assert len(files) == 8
        names = {f["name"] for f in files}
        assert "photo.jpg" in names
        assert "code.py" in names
    finally:
        shutil.rmtree(tmp)


def test_disk_usage():
    tmp = _make_temp_dir_with_files()
    try:
        sm = SystemManager(dry_run=True)
        usage = sm.get_disk_usage(tmp)
        assert usage["total_files"] == 8
        assert usage["total_size_mb"] >= 0
        assert "images" in usage["by_category"] or "documents" in usage["by_category"]
    finally:
        shutil.rmtree(tmp)


def test_organize_dry_run():
    tmp = _make_temp_dir_with_files()
    try:
        sm = SystemManager(dry_run=True)
        report = sm.organize_downloads(tmp)
        assert report.files_moved > 0
        # Files should NOT actually be moved (dry run)
        assert (Path(tmp) / "photo.jpg").exists()
    finally:
        shutil.rmtree(tmp)


def test_organize_live():
    tmp = _make_temp_dir_with_files()
    try:
        sm = SystemManager(dry_run=False)
        report = sm.organize_downloads(tmp)
        assert report.files_moved > 0
        # Files should be moved to category dirs
        assert (Path(tmp) / "images" / "photo.jpg").exists()
        assert (Path(tmp) / "documents" / "report.pdf").exists()
        assert (Path(tmp) / "code" / "code.py").exists()
    finally:
        shutil.rmtree(tmp)


def test_find_duplicates():
    tmp = tempfile.mkdtemp(prefix="suipilot_test_")
    try:
        (Path(tmp) / "file1.txt").write_text("same content")
        (Path(tmp) / "file2.txt").write_text("same content")
        (Path(tmp) / "file3.txt").write_text("different content")

        sm = SystemManager(dry_run=True)
        dupes = sm.find_duplicates(tmp)
        assert len(dupes) == 1  # One set of duplicates
        assert len(dupes[0][1]) == 2  # Two files with same content
    finally:
        shutil.rmtree(tmp)


def test_full_cleanup():
    tmp = _make_temp_dir_with_files()
    try:
        sm = SystemManager(dry_run=True)
        report = sm.full_cleanup(tmp)
        assert isinstance(report, CleanupReport)
        assert report.files_scanned > 0
    finally:
        shutil.rmtree(tmp)


def test_nonexistent_directory():
    sm = SystemManager(dry_run=True)
    files = sm.scan_directory("/nonexistent/path/12345")
    assert files == []
