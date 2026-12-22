import logging

from config import LOG_FILE
from inventory import InventoryAnalyzer
from validation import InventoryError

logger = logging.getLogger(__name__)


def configure_logging():

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(
                LOG_FILE,
                mode="w",
                encoding="utf-8"
            )
        ],
        force=True
    )


def main():

    configure_logging()

    try:

        analyzer = InventoryAnalyzer()

        analyzer.run()

    except InventoryError as error:

        logger.exception(
            "Inventory processing failed: %s",
            error
        )

    except Exception as error:

        logger.exception(

            "Unexpected application error counted and occurred : %s", 
            error
        )


if __name__ == "__main__":
    main()