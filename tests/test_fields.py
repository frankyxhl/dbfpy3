__author__ = 'Wing'

import struct
import unittest
from io import BytesIO

from dbfpy3 import fields


# Implement DbfField
class _DbfField(fields.DbfField):
    type_code = ' '
    fixed_length = 0
    default_value = 0


class FieldsTest(unittest.TestCase):

    def test_field_name(self):
        dbf_field = _DbfField(b'NAME')
        self.assertEqual(dbf_field.name, b'NAME')
        dbf_field.name = b'ID'
        self.assertEqual(dbf_field.name, b'ID')

    def test_field_name_upper_case(self):
        dbf_field = _DbfField(b'item')
        self.assertEqual(dbf_field.name, b'ITEM')

    def test_field_name_max_length(self):
        dbf_field = _DbfField(b'NAME')
        # max length 20 bytes
        with self.assertRaisesRegex(ValueError, "field name 'b'NNNNNNNNNNNNNNNNNNNNN'' must less than 20 bytes"):
            dbf_field.name = b'N' * 21

    def test_numeric_field(self):
        field = fields.DbfNumericField(b'NUM', 10, decimal_count=2)
        self.assertEqual(field.name, b'NUM')
        self.assertEqual(field.length, 10)
        self.assertEqual(field.decimal_count, 2)

        # test parse
        field_string = bytearray(struct.pack(
            '< 11s c L 2B 14s',
            b'NAME',    # Field name
            b'N',       # Field type
            1,          # Displacement of field in record
            10,         # Length of field
            2,          # Number of decimal places
            b'\x00' * 14,
        ))

        field = fields.DbfFields.parse(bytes(field_string))
        self.assertIsInstance(field, fields.DbfNumericField)
        self.assertEqual(field.to_bytes(), bytes(field_string))
        self.assertEqual(field.name, b'NAME')
        self.assertEqual(field.start, 1)
        self.assertEqual(field.length, 10)
        self.assertEqual(field.decimal_count, 2)

        self.assertEqual(field.encode(123.4), b'    123.40')

        field.length = 12
        self.assertEqual(field.encode(123.4), b'      123.40')
        self.assertEqual(field.encode(-123.4), b'     -123.40')
        self.assertEqual(field.decode(b'  123.40'), 123.4)
        self.assertEqual(field.decode(b'  123.4'), 123.4)

        field.decimal_count = 0
        self.assertEqual(field.encode(123.4), b'         123')
        self.assertEqual(field.encode(-123.4), b'        -123')
        self.assertEqual(field.decode(b'   123'), 123)
        self.assertEqual(field.decode(b'  -123'), -123)

        field_string[11] = b'F'[0]
        field = fields.DbfFields.parse(bytes(field_string))
        self.assertIsInstance(field, fields.DbfFloatField)
        self.assertEqual(field.to_bytes(), bytes(field_string))

    def test_float_field(self):
        field = fields.DbfNumericField(b'FLOAT', 10)
        self.assertEqual(field.name, b'FLOAT')
        self.assertEqual(field.length, 10)

        # test parse
        field_string = bytearray(struct.pack(
            '< 11s c L 2B 14s',
            b'NAME',    # Field name
            b'F',       # Field type
            1,          # Displacement of field in record
            10,         # Length of field
            4,          # Number of decimal places
            b'\x00' * 14,
        ))

        field = fields.DbfFields.parse(bytes(field_string))
        self.assertIsInstance(field, fields.DbfNumericField)
        self.assertEqual(field.to_bytes(), bytes(field_string))
        self.assertEqual(field.name, b'NAME')
        self.assertEqual(field.start, 1)
        self.assertEqual(field.length, 10)
        self.assertEqual(field.decimal_count, 4)

    def test_double_field(self):
        field = fields.DbfDoubleField(b'DBL', decimal_count=4)
        self.assertEqual(field.name, b'DBL')
        self.assertEqual(field.length, 8)
        self.assertEqual(field.decimal_count, 4)

        field_string = bytearray(struct.pack(
            '< 11s c L 2B 14s',
            b'VALUE',
            b'B',
            1,
            8,
            4,
            b'\x00' * 14,
        ))
        parsed = fields.DbfFields.parse(bytes(field_string))
        self.assertIsInstance(parsed, fields.DbfDoubleField)
        self.assertEqual(parsed.to_bytes(), bytes(field_string))
        self.assertEqual(parsed.length, 8)
        self.assertEqual(parsed.decimal_count, 4)

        for sample in (0.0, 3.141592653589793, -123456.7890125, 1e-12):
            encoded = parsed.encode(sample)
            self.assertEqual(len(encoded), 8)
            self.assertEqual(parsed.decode(encoded), sample)

        self.assertEqual(parsed.decode(parsed.encode(None)), 0.0)

    def test_currency_field(self):
        field = fields.DbfCurrencyField(b'NAME')
        self.assertEqual(field.name, b'NAME')
        # fixed length 8
        self.assertEqual(field.length, 8)
        # currency fixed decimal count to 4
        self.assertEqual(field.decimal_count, 4)

        # test parse
        field_string = bytearray(struct.pack(
            '< 11s c L 2B 14s',
            b'NAME',    # Field name
            b'Y',       # Field type
            1,          # Displacement of field in record
            8,          # Length of field
            4,          # Number of decimal places
            b'\x00' * 14,
        ))

        field = fields.DbfFields.parse(bytes(field_string))
        self.assertIsInstance(field, fields.DbfCurrencyField)
        self.assertEqual(field.to_bytes(), bytes(field_string))

        field_string[11] = b'I'[0]
        field_string[16] = 4
        field_string[17] = 0
        field = fields.DbfFields.parse(bytes(field_string))
        self.assertIsInstance(field, fields.DbfIntegerField)
        self.assertEqual(field.to_bytes(), bytes(field_string))

        field_string[11] = b'L'[0]
        field_string[16] = 1
        field = fields.DbfFields.parse(bytes(field_string))
        self.assertIsInstance(field, fields.DbfLogicalField)
        # self.assertEqual(field.to_bytes(), field_string)

        field_string[11] = b'D'[0]
        field_string[16] = 8
        field = fields.DbfFields.parse(bytes(field_string))
        self.assertIsInstance(field, fields.DbfDateField)
        # self.assertEqual(field.to_bytes(), field_string)

        field_string[11] = b'T'[0]
        field_string[16] = 8
        field = fields.DbfFields.parse(bytes(field_string))
        self.assertIsInstance(field, fields.DbfDateTimeField)
        # self.assertEqual(field.to_bytes(), field_string)

        field_string[11] = b'C'[0]
        field_string[16] = 200
        field = fields.DbfFields.parse(bytes(field_string))
        self.assertIsInstance(field, fields.DbfCharacterField)
        self.assertEqual(field.to_bytes(), field_string)

        field_string[11] = b'P'[0]
        field_string[16] = 4
        field = fields.DbfFields.parse(bytes(field_string))
        self.assertIsInstance(field, fields.DbfPictureField)
        # self.assertEqual(field.to_bytes(), field_string)

        field_string[11] = b'M'[0]
        field = fields.DbfFields.parse(bytes(field_string))
        self.assertIsInstance(field, fields.DbfMemoField)
        self.assertEqual(field.to_bytes(), field_string)

        field_string[11] = b'G'[0]
        field = fields.DbfFields.parse(bytes(field_string))
        self.assertIsInstance(field, fields.DbfGeneralField)
        self.assertEqual(field.to_bytes(), field_string)

        # test parse length
        field_string.pop()
        with self.assertRaises(ValueError):
            fields.DbfFields.parse(bytes(field_string))


class DbfMemoFieldTest(unittest.TestCase):

    def test_encode_str(self):
        field = fields.DbfMemoField(b'NAME')
        field.file = BytesIO()
        self.assertEqual(field.encode('test'), b'\x04\x00\x00\x00')

    def test_encode_bytes(self):
        field = fields.DbfMemoField(b'NAME')
        field.file = BytesIO()
        self.assertEqual(field.encode(b'test'), b'\x04\x00\x00\x00')


if __name__ == '__main__':
    unittest.main()
