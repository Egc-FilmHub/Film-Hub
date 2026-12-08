import os
import shutil
from datetime import datetime, timedelta, timezone

from splent_framework.seeders.BaseSeeder import BaseSeeder

from app.features.auth.models import User
from app.features.dataset.models import Author, DSMetaData, PublicationType
from app.features.dataset.services import calculate_checksum_and_size
from app.features.filmdataset.models import FilmDataset
from app.features.filmdataset.services import FilmMetricsService
from app.features.filmdataset.validator import FilmCSVValidator

CSV_EXAMPLES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "csv_examples")

SEEDED_FILM_DATASETS = [
    {
        "owner_email": "user1@example.com",
        "deposition_id": 101,
        "title": "TMDB Sci-Fi Classics",
        "description": "Curated TMDB benchmark subset of landmark science fiction films spanning 1979 to 2014.",
        "publication_doi": "10.1234/film-dataset1",
        "dataset_doi": "10.1234/film-dataset1",
        "tags": "tmdb, cinema, sci-fi",
        "author_name": "TMDB Curators",
        "author_affiliation": "Film-Hub Benchmark",
        "author_orcid": "0000-0000-0000-0101",
        "csv_filename": "tmdb_scifi_classics.csv",
    },
    {
        "owner_email": "user2@example.com",
        "deposition_id": 102,
        "title": "TMDB Drama & Crime",
        "description": "Curated TMDB benchmark subset of critically acclaimed drama and crime films from 1972 to 2008.",
        "publication_doi": "10.1234/film-dataset2",
        "dataset_doi": "10.1234/film-dataset2",
        "tags": "tmdb, cinema, drama, crime",
        "author_name": "TMDB Curators",
        "author_affiliation": "Film-Hub Benchmark",
        "author_orcid": "0000-0000-0000-0102",
        "csv_filename": "tmdb_drama_crime.csv",
    },
    {
        "owner_email": "user1@example.com",
        "deposition_id": 103,
        "title": "TMDB Animation Collection",
        "description": "Curated TMDB benchmark subset of modern animated feature films released between 1995 and 2023.",
        "publication_doi": "10.1234/film-dataset3",
        "dataset_doi": "10.1234/film-dataset3",
        "tags": "tmdb, cinema, animation",
        "author_name": "TMDB Curators",
        "author_affiliation": "Film-Hub Benchmark",
        "author_orcid": "0000-0000-0000-0103",
        "csv_filename": "tmdb_animation_collection.csv",
    },
]


class FilmdatasetSeeder(BaseSeeder):
    priority = 3  # Runs after AuthSeeder (1) and DataSetSeeder (2)

    def run(self):
        user1 = User.query.filter_by(email="user1@example.com").first()
        user2 = User.query.filter_by(email="user2@example.com").first()

        if not user1 or not user2:
            raise Exception("Users not found. Please seed users first.")

        users_by_email = {
            "user1@example.com": user1,
            "user2@example.com": user2,
        }

        validator = FilmCSVValidator()
        working_dir = os.getenv("WORKING_DIR", "")
        base_created_at = datetime.now(timezone.utc)

        for idx, spec in enumerate(SEEDED_FILM_DATASETS):
            existing_meta = DSMetaData.query.filter_by(dataset_doi=spec["dataset_doi"]).first()
            if existing_meta is not None:
                continue

            src_path = os.path.join(CSV_EXAMPLES_DIR, spec["csv_filename"])
            validation = validator.validate_file(src_path)
            if not validation.is_valid:
                raise ValueError(f"Invalid seed CSV '{spec['csv_filename']}': {'; '.join(validation.errors)}")

            metrics = FilmMetricsService.compute(validation.rows)
            checksum, file_size = calculate_checksum_and_size(src_path)

            ds_meta_data = self.seed(
                [
                    DSMetaData(
                        deposition_id=spec["deposition_id"],
                        title=spec["title"],
                        description=spec["description"],
                        publication_type=PublicationType.DATA_MANAGEMENT_PLAN,
                        publication_doi=spec["publication_doi"],
                        dataset_doi=spec["dataset_doi"],
                        tags=spec["tags"],
                    )
                ]
            )[0]

            self.seed(
                [
                    Author(
                        name=spec["author_name"],
                        affiliation=spec["author_affiliation"],
                        orcid=spec["author_orcid"],
                        ds_meta_data_id=ds_meta_data.id,
                    )
                ]
            )

            owner = users_by_email[spec["owner_email"]]
            film_dataset = self.seed(
                [
                    FilmDataset(
                        user_id=owner.id,
                        ds_meta_data_id=ds_meta_data.id,
                        created_at=base_created_at + timedelta(seconds=idx + 1),
                        csv_filename=spec["csv_filename"],
                        total_movies=metrics["total_movies"],
                        min_year=metrics["min_year"],
                        max_year=metrics["max_year"],
                        primary_genre=metrics["primary_genre"],
                        avg_rating=metrics["avg_rating"],
                        file_size=file_size,
                        checksum=checksum,
                    )
                ]
            )[0]

            dest_folder = os.path.join(working_dir, "uploads", f"user_{owner.id}", f"dataset_{film_dataset.id}")
            os.makedirs(dest_folder, exist_ok=True)
            shutil.copy(src_path, os.path.join(dest_folder, spec["csv_filename"]))
