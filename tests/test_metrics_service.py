from app.models.metric import Metric


def test_collect_and_store_metric(db_session, sample_metrics_service):
    metric = sample_metrics_service.collect_and_store(db_session)

    assert metric.id is not None
    assert metric.cpu_percent == 12.5
    assert metric.network_bytes_recv == 200


def test_metric_history_orders_latest_first(db_session, sample_metrics_service):
    first = sample_metrics_service.collect_and_store(db_session)
    second = sample_metrics_service.collect_and_store(db_session)

    history = sample_metrics_service.get_metric_history(db_session, limit=10)

    assert len(history) == 2
    assert isinstance(history[0], Metric)
    assert history[0].id == second.id
    assert history[1].id == first.id
