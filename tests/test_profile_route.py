def test_profile_logged_out_redirects_to_login(client):
    response = client.get("/profile")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_profile_stale_session_is_cleared(client, login):
    # A session can outlive its account; it must be treated as signed out.
    login(999_999)

    response = client.get("/profile")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_profile_shows_seed_user_data(client, login, seed_user_id):
    login(seed_user_id)

    response = client.get("/profile")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Demo User" in html
    assert "demo@spendly.com" in html
    assert "₹3,549.50" in html  # total spent
    assert '<p class="profile-stat-value">8</p>' in html  # transaction count
    assert '<p class="profile-stat-value">Bills</p>' in html  # top category
    assert "£" not in html and "$" not in html


def test_profile_transactions_are_newest_first(client, login, seed_user_id):
    login(seed_user_id)

    html = client.get("/profile").get_data(as_text=True)

    # Seed descriptions in date order (day 15 down to day 1).
    newest_first = ["Lunch with friends", "T-shirt", "Movie tickets",
                    "Pharmacy", "Electricity bill", "Auto fare", "Groceries"]
    positions = [html.index(d) for d in newest_first]
    assert positions == sorted(positions)
    assert html.count("<tr>") == 1 + 8  # header row + 8 expenses


def test_profile_category_breakdown_lists_all_categories(client, login, seed_user_id):
    login(seed_user_id)

    html = client.get("/profile").get_data(as_text=True)

    assert "Spending by category" in html
    assert html.count('<li class="profile-category">') == 7
    assert 'value="35" max="100"' in html  # Bills absorbs the rounding remainder


def test_profile_new_user_sees_empty_states(client, login, empty_user_id):
    login(empty_user_id)

    response = client.get("/profile")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "₹0.00" in html
    assert '<p class="profile-stat-value">0</p>' in html
    assert "No expenses yet" in html
    assert "No spending to break down yet." in html


def test_profile_hides_other_users_expenses(client, login, empty_user_id):
    # The seed user's expenses must never leak onto another user's page.
    login(empty_user_id)

    html = client.get("/profile").get_data(as_text=True)

    assert "Electricity bill" not in html
