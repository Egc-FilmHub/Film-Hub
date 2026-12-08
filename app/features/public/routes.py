import logging

from flask import jsonify, render_template
from sqlalchemy import text

from app import db
from app.feature_flags import get_all_feature_flags
from app.features.dataset.services import DataSetService
from app.features.featuremodel.services import FeatureModelService
from app.features.public import public_bp

logger = logging.getLogger(__name__)

dataset_service = DataSetService()
feature_model_service = FeatureModelService()


@public_bp.route("/")
def index():
    logger.info("Access index")
    return render_template(
        "public/index.html",
        datasets=dataset_service.latest_synchronized(),
        datasets_counter=dataset_service.count_synchronized_datasets(),
        feature_models_counter=feature_model_service.count_feature_models(),
        total_dataset_downloads=dataset_service.total_dataset_downloads(),
        total_feature_model_downloads=feature_model_service.total_feature_model_downloads(),
        total_dataset_views=dataset_service.total_dataset_views(),
        total_feature_model_views=feature_model_service.total_feature_model_views(),
    )


@public_bp.route("/health", methods=["GET"])
def health():
    """Health check endpoint verifying application and database connectivity."""
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify({"status": "ok", "database": "ok"}), 200
    except Exception:
        logger.exception("Health check failed: database unavailable")
        return jsonify({"status": "error", "database": "unavailable"}), 503


@public_bp.route("/feature-flags", methods=["GET"])
def feature_flags_status():
    """Return resolved status of registered feature flags for operational diagnostics."""
    return jsonify({"flags": get_all_feature_flags()}), 200
