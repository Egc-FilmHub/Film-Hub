"""Integration tests for Film-Hub TMDB CSV examples and FilmdatasetSeeder."""

import os
import shutil
from pathlib import Path

import pytest

from app.features.auth.models import User
from app.features.auth.seeders import AuthSeeder
from app.features.dataset.models import DataSet, PublicationType
from app.features.dataset.seeders import DataSetSeeder
from app.features.explore.repositories import ExploreRepository
from app.features.filmdataset.models import FilmDataset
from app.features.filmdataset.seeders import (
    CSV_EXAMPLES_DIR,
    SEEDED_FILM_DATASETS,
    FilmdatasetSeeder,
    ensure_demo_datasets_seeded,
)
from app.features.filmdataset.services import FilmdatasetService, FilmMetricsService
from app.features.filmdataset.validator import FilmCSVValidator

pytestmark = pytest.mark.integration


def test_csv_examples_directory_contains_valid_tmdb_datasets():
    validator = FilmCSVValidator()
    assert os.path.isdir(CSV_EXAMPLES_DIR)
    assert len(SEEDED_FILM_DATASETS) >= 3

    for spec in SEEDED_FILM_DATASETS:
        csv_path = os.path.join(CSV_EXAMPLES_DIR, spec["csv_filename"])
        assert os.path.isfile(csv_path), f"Missing curated CSV example: {csv_path}"

        result = validator.validate_file(csv_path)
        assert result.is_valid, f"{spec['csv_filename']} failed validation: {result.errors}"
        assert len(result.rows) >= 10

        metrics = FilmMetricsService.compute(result.rows)
        assert metrics["total_movies"] == len(result.rows)
        assert metrics["primary_genre"]
        assert metrics["min_year"] is not None
        assert metrics["max_year"] is not None
        assert metrics["min_year"] <= metrics["max_year"]
        assert metrics["avg_rating"] is not None
        assert 0.0 < metrics["avg_rating"] <= 10.0


def test_filmdataset_seeder_priority_runs_after_auth_and_dataset_seeders():
    assert AuthSeeder.priority < DataSetSeeder.priority < FilmdatasetSeeder.priority


def test_filmdataset_seeder_requires_seeded_users(test_app, clean_database):
    with test_app.app_context():
        with pytest.raises(Exception, match="Users not found"):
            FilmdatasetSeeder().run()


def test_filmdataset_seeder_populates_valid_datasets_and_is_idempotent(test_app, clean_database, tmp_path, monkeypatch):
    monkeypatch.setenv("WORKING_DIR", str(tmp_path))

    with test_app.app_context():
        AuthSeeder().run()
        FilmdatasetSeeder().run()
        # Running a second time must not duplicate records or raise errors.
        FilmdatasetSeeder().run()

        user1 = User.query.filter_by(email="user1@example.com").first()
        user2 = User.query.filter_by(email="user2@example.com").first()
        films = FilmDataset.query.order_by(FilmDataset.id.asc()).all()

        assert len(films) == len(SEEDED_FILM_DATASETS)

        user1_titles = {ds.ds_meta_data.title for ds in films if ds.user_id == user1.id}
        user2_titles = {ds.ds_meta_data.title for ds in films if ds.user_id == user2.id}
        assert user1_titles == {"TMDB Sci-Fi Classics", "TMDB Animation Collection"}
        assert user2_titles == {"TMDB Drama & Crime"}

        service = FilmdatasetService()
        for film in films:
            assert film.dataset_type == "film"
            assert film.ds_meta_data.dataset_doi is not None
            assert film.ds_meta_data.publication_type == PublicationType.DATA_MANAGEMENT_PLAN
            assert film.total_movies >= 10
            assert film.file_size > 0
            assert film.checksum
            assert os.path.isfile(service.get_csv_path(film))

            preview = service.get_preview_rows(film, page=1, per_page=5)
            assert preview["total"] == film.total_movies
            assert len(preview["rows"]) == 5


def test_all_seeders_load_uvl_and_film_datasets_together(test_app, clean_database, tmp_path, monkeypatch):
    src_uvl = Path(__file__).resolve().parents[2] / "dataset" / "uvl_examples"
    dst_uvl = tmp_path / "app" / "features" / "dataset" / "uvl_examples"
    shutil.copytree(src_uvl, dst_uvl)
    monkeypatch.setenv("WORKING_DIR", str(tmp_path))

    with test_app.app_context():
        AuthSeeder().run()
        DataSetSeeder().run()
        FilmdatasetSeeder().run()

        all_datasets = DataSet.query.all()
        uvl_datasets = [ds for ds in all_datasets if ds.dataset_type == "uvl"]
        film_datasets = [ds for ds in all_datasets if ds.dataset_type == "film"]

        assert len(uvl_datasets) == 4
        assert len(film_datasets) == len(SEEDED_FILM_DATASETS)

        repo = ExploreRepository()
        assert len(repo.filter(dataset_type="any")) == 4 + len(SEEDED_FILM_DATASETS)
        assert len(repo.filter(dataset_type="uvl")) == 4
        assert len(repo.filter(dataset_type="film")) == len(SEEDED_FILM_DATASETS)


def test_ensure_demo_datasets_seeded_is_idempotent_restores_csv_and_serves_explore_and_badge(
    test_app,
    test_client,
    clean_database,
    tmp_path,
    monkeypatch,
):
    monkeypatch.setenv("WORKING_DIR", str(tmp_path))

    with test_app.app_context():
        first_count = ensure_demo_datasets_seeded()
        second_count = ensure_demo_datasets_seeded()

        assert first_count == len(SEEDED_FILM_DATASETS)
        assert second_count == len(SEEDED_FILM_DATASETS)
        assert User.query.count() == 2

        first_film = FilmDataset.query.order_by(FilmDataset.id.asc()).first()
        service = FilmdatasetService()
        csv_path = Path(service.get_csv_path(first_film))
        assert csv_path.is_file()

        # Simulate Render ephemeral disk reset while DB persists: re-seeding must restore missing CSVs.
        csv_path.unlink()
        assert not csv_path.is_file()

        ensure_demo_datasets_seeded()
        assert csv_path.is_file()
        preview = service.get_preview_rows(first_film, page=1, per_page=5)
        assert preview["total"] == first_film.total_movies

    explore_resp = test_client.post("/explore", json={})
    assert explore_resp.status_code == 200
    explore_titles = {item["title"] for item in explore_resp.get_json()}
    for spec in SEEDED_FILM_DATASETS:
        assert spec["title"] in explore_titles

    doi = SEEDED_FILM_DATASETS[0]["dataset_doi"]
    doi_resp = test_client.get(f"/doi/{doi}/")
    assert doi_resp.status_code == 200
    assert 'id="open_badge_modal"' in doi_resp.get_data(as_text=True)

    badge_resp = test_client.get(f"/doi/{doi}/badge.svg")
    assert badge_resp.status_code == 200
    assert "image/svg+xml" in badge_resp.content_type
    assert "<svg" in badge_resp.get_data(as_text=True)
