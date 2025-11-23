from docvault.core.analytics import VaultAnalytics


def test_writing_stats(service, sample_docs):
    analytics = VaultAnalytics(service.db)
    stats = analytics.writing_stats()
    assert stats["total_docs"] == 5
    assert stats["total_words"] > 0
    assert "by_type" in stats
    assert "by_status" in stats


def test_tag_analysis(service, sample_docs):
    analytics = VaultAnalytics(service.db)
    result = analytics.tag_analysis()
    assert result["total_tags"] > 0
    assert result["avg_tags_per_doc"] > 0


def test_folder_analysis(service, sample_docs):
    analytics = VaultAnalytics(service.db)
    result = analytics.folder_analysis()
    assert "unfiled_docs" in result


def test_activity_timeline(service, sample_docs):
    analytics = VaultAnalytics(service.db)
    timeline = analytics.activity_timeline(days=7)
    assert len(timeline) >= 7


def test_content_analysis(service, sample_docs):
    analytics = VaultAnalytics(service.db)
    result = analytics.content_analysis()
    assert len(result["top_keywords"]) > 0
    assert result["analyzed_docs"] == 5


def test_generate_report(service, sample_docs):
    analytics = VaultAnalytics(service.db)
    report = analytics.generate_report()
    assert "writing" in report
    assert "tags" in report
    assert "folders" in report
    assert "content" in report
