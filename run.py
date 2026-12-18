"""Application entry point for HearMe."""

from app import create_app

application = create_app()

if __name__ == "__main__":
    application.run(
        host=application.config["HOST"],
        port=application.config["PORT"],
        debug=application.config["DEBUG"],
    )
