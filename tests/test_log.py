import logging
import os
import unittest
from io import StringIO
from unittest.mock import patch

from docindex_mcp.log import ConsoleFormatter, configure_console_logging


class Terminal(StringIO):
    def isatty(self) -> bool:
        return True


class ConsoleLoggingTests(unittest.TestCase):
    def test_color_modes_and_no_color(self):
        cases = [
            ("auto", Terminal(), {}, True),
            ("auto", Terminal(), {"NO_COLOR": "1"}, False),
            ("auto", StringIO(), {}, False),
            ("always", StringIO(), {"NO_COLOR": "1"}, True),
            ("never", Terminal(), {}, False),
        ]
        for mode, stream, env, colored in cases:
            with self.subTest(mode=mode, terminal=stream.isatty(), env=env):
                logger = logging.Logger("docindex_mcp")
                with (
                    patch("docindex_mcp.log.sys.stderr", stream),
                    patch("docindex_mcp.log.logging.getLogger", return_value=logger),
                    patch.dict(os.environ, env, clear=True),
                ):
                    configure_console_logging("INFO", mode)
                    logger.debug("Hidden detail")
                    logger.info("Built %d documents", 2)

                self.assertEqual("\x1b[" in stream.getvalue(), colored)
                self.assertIn("Built 2 documents", stream.getvalue())
                self.assertNotIn("Hidden detail", stream.getvalue())

    def test_color_leaves_the_log_record_unchanged(self):
        record = logging.LogRecord(
            "docindex_mcp", logging.ERROR, "test_log.py", 1, "Failure", (), None
        )
        self.assertIn(
            "\x1b[31mERROR\x1b[0m", ConsoleFormatter(color=True).format(record)
        )
        self.assertEqual(record.levelname, "ERROR")
        self.assertEqual(
            ConsoleFormatter().format(record), "ERROR docindex_mcp: Failure"
        )
