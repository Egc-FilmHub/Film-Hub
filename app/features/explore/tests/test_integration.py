"""HTTP integration tests for explore via the Flask test client."""

from datetime import datetime

import pytest

from app import db
from app.features.auth.models import User
from app.features.dataset.models import Author, DataSet, DSMetaData, PublicationType
from app.features.featuremodel.models import FeatureModel, FMMetaData
from app.features.filmdataset.models import FilmDataset

pytestmark = pytest.mark.integration


def _owner():
    user = User.query.filter_by(email="owner@example.com").first()
    if user is None:
        user = User(email="owner@example.com")
        user.set_password("ownerpass")
        db.session.add(user)
        db.session.flush()
    return user


def _make_dataset(title, description, author_name, tags, created_at, publication_type):
    ds_meta_data = DSMetaData(
        title=title,
        description=description,
        publication_type=publication_type,
        dataset_doi="10.1234/default",
        tags=tags,
    )
    db.session.add(ds_meta_data)
    db.session.flush()
    db.session.add(Author(name=author_name, affiliation="Some University", ds_meta_data_id=ds_meta_data.id))
    dataset = DataSet(user_id=_owner().id, ds_meta_data_id=ds_meta_data.id, created_at=created_at)
    fm_meta_data = FMMetaData(
        uvl_filename=f"{title.lower().replace(' ', '_')}.uvl",
        title=title,
        description=description,
        publication_type=publication_type,
        tags=tags,
    )
    db.session.add_all([dataset, fm_meta_data])
    db.session.flush()
    db.session.add(FeatureModel(data_set_id=dataset.id, fm_meta_data_id=fm_meta_data.id))
    db.session.commit()
    return dataset


def _seed_corpus(test_app):
    with test_app.app_context():
        _make_dataset(
            "Smart Home",
            "home automation product line",
            "Alice Doe",
            "iot,home",
            datetime(2024, 1, 1),
            PublicationType.JOURNAL_ARTICLE,
        )
        _make_dataset(
            "Car Configurator",
            "vehicle variability",
            "Bob Roe",
            "automotive",
            datetime(2024, 2, 1),
            PublicationType.BOOK,
        )
        _make_dataset(
            "Home Banking",
            "finance product line",
            "Carol Poe",
            "finance",
            datetime(2024, 3, 1),
            PublicationType.JOURNAL_ARTICLE,
        )


def _make_film_dataset(
    title,
    description,
    author_name,
    tags,
    created_at,
    primary_genre,
    min_year,
    max_year,
    avg_rating,
    dataset_doi="10.1234/film-int",
):
    ds_meta_data = DSMetaData(
        title=title,
        description=description,
        publication_type=PublicationType.DATA_MANAGEMENT_PLAN,
        dataset_doi=dataset_doi,
        tags=tags,
    )
    db.session.add(ds_meta_data)
    db.session.flush()
    db.session.add(Author(name=author_name, affiliation="Film-Hub", ds_meta_data_id=ds_meta_data.id))
    dataset = FilmDataset(
        user_id=_owner().id,
        ds_meta_data_id=ds_meta_data.id,
        created_at=created_at,
        csv_filename=f"{title.lower().replace(' ', '_')}.csv",
        total_movies=10,
        min_year=min_year,
        max_year=max_year,
        primary_genre=primary_genre,
        avg_rating=avg_rating,
        file_size=1024,
        checksum="cafebabe",
    )
    db.session.add(dataset)
    db.session.commit()
    return dataset


def _seed_mixed_corpus(test_app):
    _seed_corpus(test_app)
    with test_app.app_context():
        _make_film_dataset(
            "TMDB Sci-Fi Classics",
            "curated sci-fi movies",
            "TMDB Curators",
            "tmdb,sci-fi",
            datetime(2024, 6, 1),
            primary_genre="Sci-Fi",
            min_year=1979,
            max_year=2014,
            avg_rating=8.11,
            dataset_doi="10.1234/film-1",
        )
        _make_film_dataset(
            "TMDB Drama & Crime",
            "curated drama and crime movies",
            "TMDB Curators",
            "tmdb,drama",
            datetime(2024, 7, 1),
            primary_genre="Drama",
            min_year=1972,
            max_year=2008,
            avg_rating=8.54,
            dataset_doi="10.1234/film-2",
        )


def test_explore_page_renders_the_search_form(test_client):
    response = test_client.get("/explore")
    assert response.status_code == 200
    assert b"<b>Explore</b>" in response.data
    assert b'name="query"' in response.data
    assert b'name="publication_type"' in response.data
    assert b'name="dataset_type"' in response.data
    assert b'name="genre"' in response.data
    assert b'name="min_year"' in response.data
    assert b'name="max_year"' in response.data
    assert b'name="min_rating"' in response.data


def test_search_returns_only_the_matching_datasets(test_app, test_client):
    _seed_corpus(test_app)
    response = test_client.post("/explore", json={"query": "alice"})
    assert response.status_code == 200
    payload = response.get_json()
    assert [dataset["title"] for dataset in payload] == ["Smart Home"]
    assert [author["name"] for author in payload[0]["authors"]] == ["Alice Doe"]
    assert payload[0]["tags"] == ["iot", "home"]


def test_search_with_an_empty_payload_returns_every_dataset_newest_first(test_app, test_client):
    _seed_corpus(test_app)
    response = test_client.post("/explore", json={})
    assert response.status_code == 200
    assert [dataset["title"] for dataset in response.get_json()] == [
        "Home Banking",
        "Car Configurator",
        "Smart Home",
    ]


def test_search_honours_sorting_and_publication_type(test_app, test_client):
    _seed_corpus(test_app)

    oldest = test_client.post("/explore", json={"query": "home", "sorting": "oldest"})
    assert [dataset["title"] for dataset in oldest.get_json()] == ["Smart Home", "Home Banking"]

    books = test_client.post("/explore", json={"query": "", "publication_type": "book"})
    assert [dataset["title"] for dataset in books.get_json()] == ["Car Configurator"]


def test_search_returns_an_empty_list_when_nothing_matches(test_app, test_client):
    _seed_corpus(test_app)
    response = test_client.post("/explore", json={"query": "nothingmatchesthis"})
    assert response.status_code == 200
    assert response.get_json() == []


def test_search_without_a_json_body_behaves_like_an_unfiltered_search(test_app, test_client):
    _seed_corpus(test_app)
    response = test_client.post("/explore")
    assert response.status_code == 200
    assert [dataset["title"] for dataset in response.get_json()] == [
        "Home Banking",
        "Car Configurator",
        "Smart Home",
    ]


def test_search_filters_by_dataset_type_and_returns_film_metadata(test_app, test_client):
    _seed_mixed_corpus(test_app)

    films_resp = test_client.post("/explore", json={"dataset_type": "film"})
    assert films_resp.status_code == 200
    films = films_resp.get_json()
    assert [dataset["title"] for dataset in films] == ["TMDB Drama & Crime", "TMDB Sci-Fi Classics"]
    assert films[0]["dataset_type"] == "film"
    assert films[0]["primary_genre"] == "Drama"
    assert films[0]["avg_rating"] == pytest.approx(8.54, abs=1e-2)
    assert films[0]["min_year"] == 1972
    assert films[0]["max_year"] == 2008

    uvl_resp = test_client.post("/explore", json={"dataset_type": "uvl"})
    assert uvl_resp.status_code == 200
    assert [dataset["title"] for dataset in uvl_resp.get_json()] == [
        "Home Banking",
        "Car Configurator",
        "Smart Home",
    ]


def test_search_filters_by_genre_year_range_and_min_rating(test_app, test_client):
    _seed_mixed_corpus(test_app)

    by_genre = test_client.post("/explore", json={"genre": "Sci-Fi"})
    assert [dataset["title"] for dataset in by_genre.get_json()] == ["TMDB Sci-Fi Classics"]

    by_year = test_client.post("/explore", json={"min_year": "2010", "max_year": "2015"})
    assert [dataset["title"] for dataset in by_year.get_json()] == ["TMDB Sci-Fi Classics"]

    by_rating = test_client.post("/explore", json={"min_rating": "8.54"})
    assert [dataset["title"] for dataset in by_rating.get_json()] == ["TMDB Drama & Crime"]

    malformed = test_client.post("/explore", json={"min_year": "invalid", "min_rating": "nan"})
    assert malformed.status_code == 200
    assert len(malformed.get_json()) == 5

    inf_rating = test_client.post("/explore", json={"min_rating": "inf"})
    assert inf_rating.status_code == 200
    assert len(inf_rating.get_json()) == 5
