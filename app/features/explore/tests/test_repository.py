"""Repository-level tests for explore — the dataset search query against the DB."""

from datetime import datetime

import pytest

from app import db
from app.features.auth.models import User
from app.features.dataset.models import Author, DataSet, DSMetaData, PublicationType
from app.features.explore.repositories import ExploreRepository
from app.features.featuremodel.models import FeatureModel, FMMetaData
from app.features.filmdataset.models import FilmDataset

pytestmark = pytest.mark.repository


def _owner():
    user = User.query.filter_by(email="owner@example.com").first()
    if user is None:
        user = User(email="owner@example.com")
        user.set_password("ownerpass")
        db.session.add(user)
        db.session.flush()
    return user


def _make_dataset(
    title,
    description="a description",
    author_name="Anonymous Author",
    tags="",
    created_at=None,
    publication_type=PublicationType.JOURNAL_ARTICLE,
    dataset_doi="10.1234/default",
    with_feature_model=True,
):
    ds_meta_data = DSMetaData(
        title=title,
        description=description,
        publication_type=publication_type,
        dataset_doi=dataset_doi,
        tags=tags,
    )
    db.session.add(ds_meta_data)
    db.session.flush()
    db.session.add(Author(name=author_name, affiliation="Some University", ds_meta_data_id=ds_meta_data.id))
    dataset = DataSet(
        user_id=_owner().id,
        ds_meta_data_id=ds_meta_data.id,
        created_at=created_at or datetime(2024, 1, 1),
    )
    db.session.add(dataset)
    db.session.flush()
    if with_feature_model:
        fm_meta_data = FMMetaData(
            uvl_filename=f"{title.lower().replace(' ', '_')}.uvl",
            title=title,
            description=description,
            publication_type=publication_type,
            tags=tags,
        )
        db.session.add(fm_meta_data)
        db.session.flush()
        db.session.add(FeatureModel(data_set_id=dataset.id, fm_meta_data_id=fm_meta_data.id))
    db.session.commit()
    return dataset


def _seed_corpus():
    """Three searchable datasets plus two the query is expected to drop."""
    _make_dataset(
        title="Smart Home",
        description="home automation product line",
        author_name="Alice Doe",
        tags="iot,home",
        created_at=datetime(2024, 1, 1),
        publication_type=PublicationType.JOURNAL_ARTICLE,
    )
    _make_dataset(
        title="Car Configurator",
        description="vehicle variability",
        author_name="Bob Roe",
        tags="automotive",
        created_at=datetime(2024, 2, 1),
        publication_type=PublicationType.BOOK,
    )
    _make_dataset(
        title="Home Banking",
        description="finance product line",
        author_name="Carol Poe",
        tags="finance",
        created_at=datetime(2024, 3, 1),
        publication_type=PublicationType.JOURNAL_ARTICLE,
    )
    # Never returned: the query requires a non-null dataset_doi.
    _make_dataset(title="Draft Home", dataset_doi=None, created_at=datetime(2024, 4, 1))
    # Never returned: the query inner-joins feature models.
    _make_dataset(title="Modelless Home", with_feature_model=False, created_at=datetime(2024, 5, 1))


def _make_film_dataset(
    title,
    description="curated film dataset",
    author_name="TMDB Curator",
    tags="cinema,tmdb",
    created_at=None,
    publication_type=PublicationType.DATA_MANAGEMENT_PLAN,
    dataset_doi="10.1234/film-default",
    csv_filename="movies.csv",
    total_movies=10,
    min_year=1990,
    max_year=2020,
    primary_genre="Drama",
    avg_rating=8.2,
):
    ds_meta_data = DSMetaData(
        title=title,
        description=description,
        publication_type=publication_type,
        dataset_doi=dataset_doi,
        tags=tags,
    )
    db.session.add(ds_meta_data)
    db.session.flush()
    db.session.add(Author(name=author_name, affiliation="Film-Hub", ds_meta_data_id=ds_meta_data.id))
    dataset = FilmDataset(
        user_id=_owner().id,
        ds_meta_data_id=ds_meta_data.id,
        created_at=created_at or datetime(2024, 6, 1),
        csv_filename=csv_filename,
        total_movies=total_movies,
        min_year=min_year,
        max_year=max_year,
        primary_genre=primary_genre,
        avg_rating=avg_rating,
        file_size=1024,
        checksum="deadbeef",
    )
    db.session.add(dataset)
    db.session.commit()
    return dataset


def _seed_mixed_corpus():
    """Seed both UVL and Film datasets, including non-eligible drafts."""
    _seed_corpus()
    _make_film_dataset(
        title="Sci-Fi Anthology",
        description="classic space exploration cinema",
        author_name="Elena Vance",
        tags="tmdb,sci-fi",
        created_at=datetime(2024, 6, 1),
        publication_type=PublicationType.DATA_MANAGEMENT_PLAN,
        dataset_doi="10.1234/film-scifi",
        csv_filename="scifi_classics.csv",
        min_year=1979,
        max_year=2014,
        primary_genre="Sci-Fi",
        avg_rating=8.11,
    )
    _make_film_dataset(
        title="Crime Masterpieces",
        description="award winning drama and crime",
        author_name="Marco Rossi",
        tags="tmdb,drama,crime",
        created_at=datetime(2024, 7, 1),
        publication_type=PublicationType.DATA_MANAGEMENT_PLAN,
        dataset_doi="10.1234/film-crime",
        csv_filename="drama_crime.csv",
        min_year=1972,
        max_year=2008,
        primary_genre="Drama",
        avg_rating=8.6,
    )
    _make_film_dataset(
        title="Modern Animation",
        description="contemporary animated films",
        author_name="Sofia Chen",
        tags="tmdb,animation",
        created_at=datetime(2024, 8, 1),
        publication_type=PublicationType.BOOK,
        dataset_doi="10.1234/film-animation",
        csv_filename="animation_modern.csv",
        min_year=2010,
        max_year=2023,
        primary_genre="Animation",
        avg_rating=7.6,
    )
    # Never returned: film dataset without a DOI.
    _make_film_dataset(
        title="Draft Film Dataset",
        dataset_doi=None,
        created_at=datetime(2024, 9, 1),
        primary_genre="Horror",
        avg_rating=9.5,
    )


def _titles(datasets):
    return [dataset.ds_meta_data.title for dataset in datasets]


def test_blank_query_returns_every_eligible_dataset_newest_first(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        results = ExploreRepository().filter("")
        assert _titles(results) == ["Home Banking", "Car Configurator", "Smart Home"]


def test_whitespace_only_query_behaves_like_a_blank_query(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        assert _titles(ExploreRepository().filter("   ")) == ["Home Banking", "Car Configurator", "Smart Home"]


def test_query_narrows_results_to_matching_datasets(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        repository = ExploreRepository()
        assert _titles(repository.filter("banking")) == ["Home Banking"]
        assert _titles(repository.filter("home")) == ["Home Banking", "Smart Home"]
        assert _titles(repository.filter("nothingmatchesthis")) == []


def test_query_matches_author_name_case_insensitively(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        repository = ExploreRepository()
        assert _titles(repository.filter("alice")) == ["Smart Home"]
        assert _titles(repository.filter("ALICE")) == ["Smart Home"]


def test_query_matches_tags(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        assert _titles(ExploreRepository().filter("automotive")) == ["Car Configurator"]


def test_query_is_normalized_for_accents_and_punctuation(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        repository = ExploreRepository()
        assert _titles(repository.filter("hóme")) == ["Home Banking", "Smart Home"]
        assert _titles(repository.filter("¿home?!")) == ["Home Banking", "Smart Home"]


def test_multiple_words_are_combined_with_or(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        results = ExploreRepository().filter("banking automotive")
        assert _titles(results) == ["Home Banking", "Car Configurator"]


def test_oldest_sorting_reverses_the_result_order(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        repository = ExploreRepository()
        assert _titles(repository.filter("home", sorting="oldest")) == ["Smart Home", "Home Banking"]
        assert _titles(repository.filter("home", sorting="newest")) == ["Home Banking", "Smart Home"]


def test_datasets_without_a_doi_or_a_feature_model_are_never_returned(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        repository = ExploreRepository()
        assert _titles(repository.filter("draft")) == []
        assert _titles(repository.filter("modelless")) == []


def test_publication_type_narrows_the_results(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        repository = ExploreRepository()
        assert _titles(repository.filter("", publication_type="book")) == ["Car Configurator"]
        assert _titles(repository.filter("", publication_type="article")) == ["Home Banking", "Smart Home"]


def test_unknown_publication_type_is_ignored(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        repository = ExploreRepository()
        assert _titles(repository.filter("", publication_type="any")) == _titles(
            repository.filter("", publication_type="not-a-publication-type")
        )


def test_tags_narrow_the_results(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        repository = ExploreRepository()
        assert _titles(repository.filter("", tags=["iot"])) == ["Smart Home"]
        assert _titles(repository.filter("", tags=["automotive", "finance"])) == ["Home Banking", "Car Configurator"]
        assert _titles(repository.filter("", tags=["nonexistent"])) == []


def test_tags_combine_with_the_query(test_app, clean_database):
    with test_app.app_context():
        _seed_corpus()
        repository = ExploreRepository()
        # "home" alone matches two datasets; the tag narrows them to one.
        assert _titles(repository.filter("home")) == ["Home Banking", "Smart Home"]
        assert _titles(repository.filter("home", tags=["iot"])) == ["Smart Home"]


def test_mixed_corpus_returns_uvl_and_film_datasets_but_excludes_ineligible(test_app, clean_database):
    with test_app.app_context():
        _seed_mixed_corpus()
        results = ExploreRepository().filter("")
        assert _titles(results) == [
            "Modern Animation",
            "Crime Masterpieces",
            "Sci-Fi Anthology",
            "Home Banking",
            "Car Configurator",
            "Smart Home",
        ]


def test_dataset_type_filter_separates_uvl_and_film_and_ignores_unknown(test_app, clean_database):
    with test_app.app_context():
        _seed_mixed_corpus()
        repository = ExploreRepository()
        assert _titles(repository.filter("", dataset_type="uvl")) == [
            "Home Banking",
            "Car Configurator",
            "Smart Home",
        ]
        assert _titles(repository.filter("", dataset_type="film")) == [
            "Modern Animation",
            "Crime Masterpieces",
            "Sci-Fi Anthology",
        ]
        assert _titles(repository.filter("", dataset_type="any")) == _titles(
            repository.filter("", dataset_type="unknown-type")
        )


def test_query_matches_film_primary_genre_and_csv_filename(test_app, clean_database):
    with test_app.app_context():
        _seed_mixed_corpus()
        repository = ExploreRepository()
        assert _titles(repository.filter("scifi_classics")) == ["Sci-Fi Anthology"]
        assert _titles(repository.filter("animation")) == ["Modern Animation"]


def test_genre_filter_matches_case_insensitively_and_excludes_uvl(test_app, clean_database):
    with test_app.app_context():
        _seed_mixed_corpus()
        repository = ExploreRepository()
        assert _titles(repository.filter("", genre="sci-fi")) == ["Sci-Fi Anthology"]
        assert _titles(repository.filter("", genre="DRAMA")) == ["Crime Masterpieces"]
        assert _titles(repository.filter("", genre="Western")) == []


def test_year_range_filter_boundary_values(test_app, clean_database):
    with test_app.app_context():
        _seed_mixed_corpus()
        repository = ExploreRepository()
        # Exact upper boundary: Crime Masterpieces ends in 2008, Sci-Fi ends in 2014.
        assert _titles(repository.filter("", min_year=2014)) == ["Modern Animation", "Sci-Fi Anthology"]
        assert _titles(repository.filter("", min_year=2015)) == ["Modern Animation"]
        # Exact lower boundary: Crime Masterpieces starts in 1972, Sci-Fi starts in 1979.
        assert _titles(repository.filter("", max_year=1979)) == ["Crime Masterpieces", "Sci-Fi Anthology"]
        assert _titles(repository.filter("", max_year=1978)) == ["Crime Masterpieces"]
        # Combined overlapping range [2009, 2012]: matches Sci-Fi (1979-2014) and Animation (2010-2023).
        assert _titles(repository.filter("", min_year=2009, max_year=2012)) == [
            "Modern Animation",
            "Sci-Fi Anthology",
        ]
        # Inverted range must return no datasets.
        assert _titles(repository.filter("", min_year=2020, max_year=1990)) == []


def test_min_rating_filter_boundary_values(test_app, clean_database):
    with test_app.app_context():
        _seed_mixed_corpus()
        repository = ExploreRepository()
        # Exact boundary 8.11 (rounds down in float32) still includes Sci-Fi (8.11) and Crime (8.6).
        assert _titles(repository.filter("", min_rating=8.11)) == ["Crime Masterpieces", "Sci-Fi Anthology"]
        assert _titles(repository.filter("", min_rating=8.12)) == ["Crime Masterpieces"]
        # Exact boundary 7.6 (also rounds down in float32) includes all three film datasets and excludes UVL.
        assert _titles(repository.filter("", min_rating=7.6)) == [
            "Modern Animation",
            "Crime Masterpieces",
            "Sci-Fi Anthology",
        ]
        assert _titles(repository.filter("", min_rating=9.0)) == []


def test_pairwise_combined_cinema_filters_and_conflicts(test_app, clean_database):
    with test_app.app_context():
        _seed_mixed_corpus()
        repository = ExploreRepository()
        assert _titles(
            repository.filter(
                query="tmdb",
                sorting="oldest",
                dataset_type="film",
                min_year=2000,
                max_year=2015,
                min_rating=8.0,
            )
        ) == ["Sci-Fi Anthology", "Crime Masterpieces"]
        # Conflicting UVL dataset type + cinema genre returns empty list.
        assert _titles(repository.filter("", dataset_type="uvl", genre="Sci-Fi")) == []


def test_invalid_or_empty_numeric_filters_are_safely_ignored(test_app, clean_database):
    with test_app.app_context():
        _seed_mixed_corpus()
        repository = ExploreRepository()
        expected = _titles(repository.filter(""))
        assert _titles(repository.filter("", min_year="", max_year="bad", min_rating="nan-val")) == expected
        assert _titles(repository.filter("", min_rating="nan")) == expected
        assert _titles(repository.filter("", min_rating="inf")) == expected
        assert _titles(repository.filter("", min_rating="-inf")) == expected
        assert _titles(repository.filter(query=2010, genre=None, dataset_type=None)) == []
        results = repository.filter(query="", genre=None, dataset_type=None, tags="tmdb, sci-fi")
        assert _titles(results) == ["Modern Animation", "Crime Masterpieces", "Sci-Fi Anthology"]
        assert _titles(repository.filter(query="", tags="sci-fi")) == ["Sci-Fi Anthology"]
