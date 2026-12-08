from splent_framework.services.BaseService import BaseService

from app.features.explore.repositories import ExploreRepository


class ExploreService(BaseService):
    def __init__(self):
        super().__init__(ExploreRepository())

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
        return self.repository.filter(
            query=query,
            sorting=sorting,
            publication_type=publication_type,
            tags=tags,
            dataset_type=dataset_type,
            genre=genre,
            min_year=min_year,
            max_year=max_year,
            min_rating=min_rating,
            **kwargs,
        )
