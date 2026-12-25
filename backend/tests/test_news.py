import news_client


def test_an_unreadable_publish_date_sorts_behind_a_real_one(monkeypatch):
    feeds = {
        "realmadrid": [
            {"title": "undated", "link": "https://example.com/u", "published": "not a date"},
            {"title": "newer", "link": "https://example.com/n", "published": "Fri, 02 Jan 2026 12:00:00 GMT"},
        ],
        "barcelona": [
            {"title": "older", "link": "https://example.com/o", "published": "Thu, 01 Jan 2026 12:00:00 GMT"},
        ],
    }
    monkeypatch.setattr(news_client, "_fetch", lambda slug: feeds[slug])

    articles = news_client.for_teams(["Real Madrid CF", "FC Barcelona", "Unknown FC"])

    assert [a["title"] for a in articles] == ["newer", "older", "undated"]
    assert [a["team_name"] for a in articles] == ["Real Madrid CF", "FC Barcelona", "Real Madrid CF"]
