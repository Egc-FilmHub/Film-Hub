import math
import re

import unidecode
from splent_framework.repositories.BaseRepository import BaseRepository
from sqlalchemy import and_, or_
from sqlalchemy.orm import with_polymorphic

from app.features.dataset.models import Author, DataSet, DSMetaData, PublicationType
from app.features.featuremodel.models import FeatureModel, FMMetaData
from app.features.filmdataset.models import FilmDataset

# MariaDB stores db.Float columns as IEEE-754 32-bit FLOAT, where values like
# 8.11 or 8.54 round down by up to ~1e-6. Subtracting 1e-5 preserves exact
# boundary inclusion at 0.01 rating granularity without altering schema types.
FLOAT32_EPSILON = 1e-5


def _coerce_str(value, default=""):
    if value is None:
        return default
    return value if isinstance(value, str) else str(value)


def _parse_int(value):
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, str):
        value = value.strip()
        if not value:
            return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _parse_float(value):
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, str):
        value = value.strip()
        if not value:
            return None
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(parsed):
        return None
    return parsed


class ExploreRepository(BaseRepository):
    def __init__(self):
        super().__init__(DataSet)

    def filter(
        self,
        query="",
        sorting="newest",
        publication_type="any",
        tags=None,
        dataset_type="any",
        genre="",
        min_year=None,
        max_year=None,
        min_rating=None,
        **kwargs,
    ):
        parsed_min_year = _parse_int(min_year)
        parsed_max_year = _parse_int(max_year)
        parsed_min_rating = _parse_float(min_rating)

        if parsed_min_year is not None and parsed_max_year is not None and parsed_min_year > parsed_max_year:
            return []

        poly_dataset = with_polymorphic(DataSet, [FilmDataset])

        # Normalize and remove unwanted characters
        normalized_query = unidecode.unidecode(_coerce_str(query)).lower()
        cleaned_query = re.sub(r'[,.":\'()\[\]^;!¡¿?]', "", normalized_query)

        filters = []
        for word in cleaned_query.split():
            filters.append(DSMetaData.title.ilike(f"%{word}%"))
            filters.append(DSMetaData.description.ilike(f"%{word}%"))
            filters.append(Author.name.ilike(f"%{word}%"))
            filters.append(Author.affiliation.ilike(f"%{word}%"))
            filters.append(Author.orcid.ilike(f"%{word}%"))
            filters.append(FMMetaData.uvl_filename.ilike(f"%{word}%"))
            filters.append(FMMetaData.title.ilike(f"%{word}%"))
            filters.append(FMMetaData.description.ilike(f"%{word}%"))
            filters.append(FMMetaData.publication_doi.ilike(f"%{word}%"))
            filters.append(FMMetaData.tags.ilike(f"%{word}%"))
            filters.append(DSMetaData.tags.ilike(f"%{word}%"))
            filters.append(poly_dataset.FilmDataset.csv_filename.ilike(f"%{word}%"))
            filters.append(poly_dataset.FilmDataset.primary_genre.ilike(f"%{word}%"))

        datasets = (
            self.session.query(poly_dataset)
            .join(poly_dataset.ds_meta_data)
            .outerjoin(DSMetaData.authors)
            .outerjoin(poly_dataset.feature_models)
            .outerjoin(FeatureModel.fm_meta_data)
            .filter(DSMetaData.dataset_doi.isnot(None))  # Exclude datasets with empty dataset_doi
            .filter(
                or_(
                    and_(poly_dataset.dataset_type == "uvl", FeatureModel.id.isnot(None)),
                    and_(poly_dataset.dataset_type == "film", poly_dataset.FilmDataset.csv_filename.isnot(None)),
                )
            )
            .distinct()
        )

        if filters:
            datasets = datasets.filter(or_(*filters))

        normalized_pub_type = _coerce_str(publication_type, "any").strip().lower() or "any"
        if normalized_pub_type != "any":
            matching_type = None
            for member in PublicationType:
                if member.value.lower() == normalized_pub_type:
                    matching_type = member
                    break

            if matching_type is not None:
                datasets = datasets.filter(DSMetaData.publication_type == matching_type.name)

        if isinstance(tags, str):
            normalized_tags = [tag.strip() for tag in tags.split(",") if tag.strip()]
        elif tags:
            normalized_tags = [_coerce_str(tag).strip() for tag in tags if _coerce_str(tag).strip()]
        else:
            normalized_tags = []

        if normalized_tags:
            datasets = datasets.filter(or_(*(DSMetaData.tags.ilike(f"%{tag}%") for tag in normalized_tags)))

        normalized_dataset_type = _coerce_str(dataset_type, "any").strip().lower() or "any"
        if normalized_dataset_type in ("uvl", "film"):
            datasets = datasets.filter(poly_dataset.dataset_type == normalized_dataset_type)

        cleaned_genre = _coerce_str(genre).strip()
        if cleaned_genre:
            datasets = datasets.filter(
                poly_dataset.dataset_type == "film",
                poly_dataset.FilmDataset.primary_genre.ilike(f"%{cleaned_genre}%"),
            )

        if parsed_min_year is not None:
            datasets = datasets.filter(
                poly_dataset.dataset_type == "film",
                poly_dataset.FilmDataset.max_year.isnot(None),
                poly_dataset.FilmDataset.max_year >= parsed_min_year,
            )

        if parsed_max_year is not None:
            datasets = datasets.filter(
                poly_dataset.dataset_type == "film",
                poly_dataset.FilmDataset.min_year.isnot(None),
                poly_dataset.FilmDataset.min_year <= parsed_max_year,
            )

        if parsed_min_rating is not None:
            datasets = datasets.filter(
                poly_dataset.dataset_type == "film",
                poly_dataset.FilmDataset.avg_rating.isnot(None),
                poly_dataset.FilmDataset.avg_rating >= parsed_min_rating - FLOAT32_EPSILON,
            )

        # Order by created_at
        if sorting == "oldest":
            datasets = datasets.order_by(poly_dataset.created_at.asc())
        else:
            datasets = datasets.order_by(poly_dataset.created_at.desc())

        return datasets.all()
