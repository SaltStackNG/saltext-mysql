"""
unit tests for the mysql_cache cache
"""

import logging
from unittest.mock import MagicMock
from unittest.mock import call
from unittest.mock import patch

import pytest
from salt.exceptions import SaltCacheError

from saltext.mysql.cache import mysql_cache

log = logging.getLogger(__name__)

pytestmark = [
    pytest.mark.skipif(mysql_cache.MySQLdb is None, reason="No python mysql client installed.")
]


@pytest.fixture
def configure_loader_modules():
    return {mysql_cache: {}}


def test_run_query():
    """
    Tests that a SaltCacheError is raised when there is a problem writing to the
    cache file.
    """
    with patch("MySQLdb.connect", MagicMock()) as mock_connect:
        expected_calls = call.cursor().execute("SELECT 1;")
        mysql_cache.run_query(conn=mock_connect, query="SELECT 1;")
        mock_connect.assert_has_calls((expected_calls,), True)


def test_store():
    """
    Tests that the store function writes the data to the serializer for storage.
    """

    mock_connect_client = MagicMock()
    with patch.object(mysql_cache, "_init_client"):
        with patch.dict(
            mysql_cache.__context__,
            {
                "mysql_table_name": "salt",
                "mysql_client": mock_connect_client,
            },
        ):
            with patch.object(mysql_cache, "run_query") as mock_run_query:
                mock_run_query.return_value = (MagicMock(), 1)

                expected_calls = [
                    call(
                        mock_connect_client,
                        "REPLACE INTO salt (bank, etcd_key, data) values(%s,%s,%s)",
                        args=("minions/minion", "key1", b"\xa4data"),
                    )
                ]

                try:
                    mysql_cache.store(bank="minions/minion", key="key1", data="data")
                except SaltCacheError:
                    pytest.fail("This test should not raise an exception")
                mock_run_query.assert_has_calls(expected_calls, True)

            with patch.object(mysql_cache, "run_query") as mock_run_query:
                mock_run_query.return_value = (MagicMock(), 2)

                expected_calls = [
                    call(
                        mock_connect_client,
                        "REPLACE INTO salt (bank, etcd_key, data) values(%s,%s,%s)",
                        args=("minions/minion", "key2", b"\xa4data"),
                    )
                ]

                try:
                    mysql_cache.store(bank="minions/minion", key="key2", data="data")
                except SaltCacheError:
                    pytest.fail("This test should not raise an exception")
                mock_run_query.assert_has_calls(expected_calls, True)

            with patch.object(mysql_cache, "run_query") as mock_run_query:
                mock_run_query.return_value = (MagicMock(), 0)
                with pytest.raises(SaltCacheError) as exc_info:
                    mysql_cache.store(bank="minions/minion", key="data", data="data")
                expected = "Error storing minions/minion data returned 0"
                assert expected in str(exc_info.value)


def test_fetch():
    """
    Tests that the fetch function reads the data from the serializer for storage.
    """

    with patch.object(mysql_cache, "_init_client"):
        with patch("MySQLdb.connect") as mock_connect:
            mock_connection = mock_connect.return_value
            cursor = mock_connection.cursor.return_value
            cursor.fetchone.return_value = (b"\xa5hello",)

            with patch.dict(
                mysql_cache.__context__,
                {
                    "mysql_client": mock_connection,
                    "mysql_table_name": "salt",
                },
            ):
                ret = mysql_cache.fetch(bank="bank", key="key")
                assert ret == "hello"


def test_flush():
    """
    Tests the flush function in mysql_cache.
    """
    mock_connect_client = MagicMock()
    with patch.object(mysql_cache, "_init_client"):
        with patch.dict(
            mysql_cache.__context__,
            {"mysql_client": mock_connect_client, "mysql_table_name": "salt"},
        ):
            with patch.object(mysql_cache, "run_query") as mock_run_query:

                expected_calls = [
                    call(
                        mock_connect_client,
                        "DELETE FROM salt WHERE bank=%s",
                        args=("bank",),
                    ),
                ]
                mock_run_query.return_value = (MagicMock(), "")
                mysql_cache.flush(bank="bank")
                mock_run_query.assert_has_calls(expected_calls, True)

                expected_calls = [
                    call(
                        mock_connect_client,
                        "DELETE FROM salt WHERE bank=%s AND etcd_key=%s",
                        args=("bank", "key"),
                    )
                ]
                mysql_cache.flush(bank="bank", key="key")
                mock_run_query.assert_has_calls(expected_calls, True)


def test_init_client():
    """
    Tests that the _init_client places the correct information in __context__
    """
    with patch.dict(
        mysql_cache.__opts__,
        {"mysql.max_allowed_packet": 100000},
    ):
        with patch.object(mysql_cache, "_create_table"):
            mysql_cache._init_client()

            assert "mysql_table_name" in mysql_cache.__context__
            assert mysql_cache.__context__["mysql_table_name"] == "salt"

            assert "mysql_kwargs" in mysql_cache.__context__
            assert mysql_cache.__context__["mysql_kwargs"]["autocommit"]
            assert mysql_cache.__context__["mysql_kwargs"]["host"] == "127.0.0.1"
            assert mysql_cache.__context__["mysql_kwargs"]["db"] == "salt_cache"
            assert mysql_cache.__context__["mysql_kwargs"]["port"] == 3306
            assert mysql_cache.__context__["mysql_kwargs"]["max_allowed_packet"] == 100000
            assert not mysql_cache.__context__["mysql_fresh_connection"]

    with patch.dict(
        mysql_cache.__opts__,
        {
            "mysql.max_allowed_packet": 100000,
            "mysql.db": "salt_mysql_db",
            "mysql.host": "mysql-host",
            "mysql.fresh_connection": True,
        },
    ):
        with patch.object(mysql_cache, "_create_table"):
            mysql_cache._init_client()

            assert "mysql_table_name" in mysql_cache.__context__
            assert mysql_cache.__context__["mysql_table_name"] == "salt"

            assert "mysql_kwargs" in mysql_cache.__context__
            assert mysql_cache.__context__["mysql_kwargs"]["autocommit"]
            assert mysql_cache.__context__["mysql_kwargs"]["host"] == "mysql-host"
            assert mysql_cache.__context__["mysql_kwargs"]["db"] == "salt_mysql_db"
            assert mysql_cache.__context__["mysql_kwargs"]["port"] == 3306
            assert mysql_cache.__context__["mysql_kwargs"]["max_allowed_packet"] == 100000
            assert mysql_cache.__context__["mysql_fresh_connection"]


def _ls_with_rows(bank, rows):
    """
    Run ls() against a mocked ``SELECT bank, etcd_key`` result and return the
    result together with the ``run_query`` mock.
    """
    cursor = MagicMock()
    cursor.fetchall.return_value = rows
    with patch.object(mysql_cache, "_init_client"):
        with patch.dict(
            mysql_cache.__context__,
            {"mysql_table_name": "salt", "mysql_client": MagicMock()},
        ):
            with patch.object(mysql_cache, "run_query") as mock_run_query:
                mock_run_query.return_value = (cursor, len(rows))
                result = mysql_cache.ls(bank=bank)
    return result, mock_run_query


def test_ls_direct_keys():
    """
    Tests that ls() returns direct keys stored under exactly the given bank.

    After store(bank='fnord/kevin/stuart', key='roscivs', data=...) the cache
    contract requires cache.list('fnord/kevin/stuart') == ['roscivs'].
    """
    result, mock_run_query = _ls_with_rows(
        "fnord/kevin/stuart", [("fnord/kevin/stuart", "roscivs")]
    )
    assert sorted(result) == ["roscivs"]
    mock_run_query.assert_called_once()
    assert mock_run_query.call_args.kwargs["args"] == (
        "fnord/kevin/stuart",
        "fnord/kevin/stuart/%",
    )


def test_ls_subbanks_for_manage_present():
    """
    Tests that ls() returns sub-bank names when data is stored under nested
    banks: the manage.present use case (saltstack/salt#66102).

    Minion data is stored as store(bank='minions/<id>', key='data', ...), so
    cache.list('minions') must return the minion IDs.
    """
    result, _ = _ls_with_rows(
        "minions",
        [
            ("minions/minion1", "data"),
            ("minions/minion1", "mine"),
            ("minions/minion2", "data"),
        ],
    )
    assert sorted(result) == ["minion1", "minion2"]


def test_ls_combined_direct_and_subbanks():
    """
    Tests that ls() returns both direct keys and first-level sub-bank names
    when both are present, without duplicates and without deeper path parts.
    """
    result, _ = _ls_with_rows(
        "somebank",
        [
            ("somebank", "key1"),
            ("somebank", "key2"),
            ("somebank/child", "x"),
            ("somebank/child/grandchild", "y"),
        ],
    )
    assert sorted(result) == ["child", "key1", "key2"]


def test_ls_trailing_slash():
    """
    Tests that a trailing slash in the bank name does not change the result.
    """
    result, mock_run_query = _ls_with_rows(
        "somebank/", [("somebank", "key1"), ("somebank/child", "x")]
    )
    assert sorted(result) == ["child", "key1"]
    assert mock_run_query.call_args.kwargs["args"] == ("somebank", "somebank/%")


def test_create_table():
    """
    Tests that the _create_table
    """

    mock_connect_client = MagicMock()
    with patch.dict(
        mysql_cache.__context__,
        {
            "mysql_table_name": "salt",
            "mysql_client": mock_connect_client,
            "mysql_kwargs": {"db": "salt_cache"},
        },
    ):
        with patch.object(mysql_cache, "run_query") as mock_run_query:
            mock_run_query.return_value = (MagicMock(), 1)

            sql_call = """CREATE TABLE IF NOT EXISTS salt (
      bank CHAR(255),
      etcd_key CHAR(255),
      data MEDIUMBLOB,
      last_update TIMESTAMP NOT NULL
                  DEFAULT CURRENT_TIMESTAMP
                  ON UPDATE CURRENT_TIMESTAMP,
      PRIMARY KEY(bank, etcd_key)
    );"""
            expected_calls = [call(mock_connect_client, sql_call)]
            try:
                mysql_cache._create_table()
            except SaltCacheError:
                pytest.fail("This test should not raise an exception")
            mock_run_query.assert_has_calls(expected_calls, True)
