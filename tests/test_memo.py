import struct
import unittest
from io import BytesIO

from dbfpy3.dbf import Dbf
from dbfpy3.memo import MemoFile


class FieldsTest(unittest.TestCase):

    def test_memo(self):
        stream = BytesIO()
        memo = MemoFile(stream, new=True)
        self.assertEqual(memo.write(b'test'), 1)
        data = stream.getvalue()
        self.assertEqual(len(data), 1024)
        self.assertEqual(data[:8], b'\x00\x00\x00\x02\x00\x00\x02\x00')

    def test_dbase3_without_memo(self):
        # dBase III (0x03) with non-zero RAM pointers at field bytes 12..15
        # and extra 0x00 padding byte after 0x0D header terminator
        f1 = struct.pack(
            '< 11s c I 2B 14s', b'CODE\x00', b'C', 0, 2, 0, b'\0' * 14
        )
        f2 = struct.pack(
            '< 11s c I 2B 14s', b'TITLE\x00', b'C', 16777216, 10, 0, b'\0' * 14
        )
        header_len = 32 + 64 + 2  # 0x0D followed by 0x00 padding byte
        record_len = 1 + 2 + 10
        hdr = struct.pack(
            '< 4B I 2H 16s 2B 2s',
            0x03, 121, 6, 23, 2, header_len, record_len,
            b'\0' * 16, 0, 0, b'\0\0'
        )
        rec0 = b' ' + b'A1' + b'First     '
        rec1 = b'*' + b'B2' + b'Second    '
        raw = hdr + f1 + f2 + b'\x0D\x00' + rec0 + rec1 + b'\x1A'

        dbf = Dbf(BytesIO(raw), read_only=True)
        self.assertEqual(dbf.header.signature, 0x03)
        self.assertEqual(dbf.header.header_length, header_len)
        self.assertEqual(len(dbf), 2)
        self.assertEqual(dbf[0]['CODE'], 'A1')
        self.assertEqual(dbf[0]['TITLE'], 'First')
        self.assertFalse(dbf[0].deleted)
        self.assertEqual(dbf[1]['CODE'], 'B2')
        self.assertEqual(dbf[1]['TITLE'], 'Second')
        self.assertTrue(dbf[1].deleted)

    def test_dbase3_with_dbt_memo(self):
        # dBase III+ with memo (0x83) uses 10-byte ASCII block numbers + .DBT
        dbt_stream = BytesIO()
        dbt = MemoFile(dbt_stream, fpt=False, new=True)
        blk = dbt.write(b'Hello dBase III memo')
        self.assertEqual(blk, 1)
        dbt_stream.seek(0)

        f_name = struct.pack(
            '< 11s c I 2B 14s', b'NAME\x00', b'C', 0, 8, 0, b'\0' * 14
        )
        f_note = struct.pack(
            '< 11s c I 2B 14s', b'NOTE\x00', b'M', 9999, 10, 0, b'\0' * 14
        )
        header_len = 32 + 64 + 2
        record_len = 1 + 8 + 10
        hdr = struct.pack(
            '< 4B I 2H 16s 2B 2s',
            0x83, 121, 6, 23, 2, header_len, record_len,
            b'\0' * 16, 0, 0, b'\0\0'
        )
        rec0 = b' ' + b'ItemOne ' + b'         1'
        rec1 = b' ' + b'ItemTwo ' + b'          '
        dbf_stream = BytesIO(hdr + f_name + f_note + b'\x0D\x00' + rec0 + rec1)

        dbf = Dbf(dbf_stream, read_only=True, memo_file=dbt_stream)
        self.assertEqual(dbf.header.signature, 0x83)
        self.assertEqual(dbf[0]['NAME'], 'ItemOne')
        self.assertEqual(dbf[0]['NOTE'], 'Hello dBase III memo')
        self.assertEqual(dbf[1]['NAME'], 'ItemTwo')
        self.assertEqual(dbf[1]['NOTE'], '')

