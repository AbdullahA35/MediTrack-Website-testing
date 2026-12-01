"""Isolated local server process used only by Selenium tests."""

import os
import sys


def main() -> None:
    uri = os.environ.get("MEDITRACK_DATABASE_URI", "")
    if os.environ.get("MEDITRACK_UI_TEST_MODE") != "1" or not uri.endswith("/ui_test.sqlite3"):
        raise SystemExit("Refusing to start UI server without a dedicated temporary test database.")

    # Import only after the fixture has injected the isolated database URI.
    from app import app
    from database import db
    from models import Medicine, User
    from datetime import date, timedelta

    with app.app_context():
        db.create_all()
        user = User(username="ui_test_user", email="ui-test@example.invalid")
        user.set_password("UiTestPass123")
        db.session.add(user)
        db.session.flush()
        db.session.add(
            Medicine(
                name="Seed Medicine",
                batch_number="UI-BATCH-001",
                category="tablet",
                quantity=25,
                price=12.5,
                expiry_date=date.today() + timedelta(days=180),
                low_stock_alert=5,
                user_id=user.id,
            )
        )

        expired_user = User(username="ui_expired_user", email="ui-expired@example.invalid")
        expired_user.set_password("UiExpiredPass123")
        db.session.add(expired_user)
        db.session.flush()
        db.session.add(
            Medicine(
                name="Expired Seed Medicine",
                batch_number="UI-EXP-001",
                category="syrup",
                quantity=4,
                price=5.0,
                expiry_date=date.today() - timedelta(days=10),
                low_stock_alert=5,
                user_id=expired_user.id,
            )
        )
        db.session.commit()

    port = int(sys.argv[1])
    app.run(host="127.0.0.1", port=port, threaded=True, use_reloader=False)


if __name__ == "__main__":
    main()
