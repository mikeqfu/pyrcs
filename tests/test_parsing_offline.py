"""Offline regression tests for railway table and mileage parsing."""

from types import SimpleNamespace

import pandas as pd
import pytest

from pyrcs.line_data.elr_mileage import _parse_mileage_data
from pyrcs.parser import parse_table


@pytest.mark.parametrize('as_dataframe', [False, True])
def test_parse_station_tables(as_dataframe):
    source = SimpleNamespace(content=b"""
        <table>
          <thead><tr><th>Station</th><th>Owner <em>history</em></th><th>CRS</th></tr></thead>
          <tbody>
            <tr><td rowspan="3">Example Road</td><td><details>
              <summary>New Owner <em>since 2020</em></summary>
              Former Owner <em>until 2020</em>
            </details></td><td>EXR</td></tr>
            <tr><td>Branch Owner</td><td>EXB</td></tr>
          </tbody>
        </table>
        <table>
          <thead><tr><th>Station</th><th>CRS</th></tr></thead>
          <tbody>
            <tr><td rowspan="invalid">Example Central</td><td>EXC</td></tr>
            <tr><td>Example West</td></tr>
            <tr></tr>
          </tbody>
        </table>
    """)

    tables, _ = parse_table(source, as_dataframe=as_dataframe)

    expected_tables = [
        (
            ['Station', 'Owner (history)', 'CRS'],
            [
                ['Example Road', 'New Owner (since 2020) / Former Owner (until 2020)', 'EXR'],
                ['Example Road', 'Branch Owner', 'EXB'],
            ],
        ),
        (
            ['Station', 'CRS'],
            [['Example Central', 'EXC'], ['Example West', '\xa0']],
        ),
    ]
    if as_dataframe:
        assert len(tables) == len(expected_tables)
        for table, (columns, records) in zip(tables, expected_tables):
            pd.testing.assert_frame_equal(table, pd.DataFrame(records, columns=columns))
    else:
        assert tables == expected_tables


def test_parse_mileage_data_with_multiple_connections():
    mileage_data = pd.DataFrame([
        ['0.00', 'Example Junction with ABC (1.20) / DEF2 (2.40)'],
        ['1.20', 'Example East with GHI and later JKL (3.60) and MNO'],
        ['2.00', 'Example Terminus'],
    ])

    parsed = _parse_mileage_data(mileage_data)

    expected = {
        'Mileage': ['0.0000', '1.0440', '2.0000'],
        'Mileage_Note': ['', '', ''],
        'Miles_Chains': ['0.00', '1.20', '2.00'],
        'Node': ['Example Junction', 'Example East', 'Example Terminus'],
        'Connection': ['ABC (1.20) / DEF2 (2.40)', 'GHI and later JKL (3.60) and MNO', ''],
        'Link_1': ['ABC (1.20)', 'GHI', ''],
        'Link_2': ['DEF2 (2.40)', 'JKL (3.60)', ''],
        'Link_3': ['', 'MNO', ''],
        'Link_1_ELR': ['ABC', 'GHI', ''],
        'Link_1_Mile_Chain': ['1.20', '', ''],
        'Link_2_ELR': ['DEF2', 'JKL', ''],
        'Link_2_Mile_Chain': ['2.40', '3.60', ''],
        'Link_3_ELR': ['', 'MNO', ''],
        'Link_3_Mile_Chain': ['', '', ''],
    }
    assert parsed.to_dict(orient='list') == expected
