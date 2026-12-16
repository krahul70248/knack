# --------------------------------------------------------------------------------------------
# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License. See License.txt in the project root for license information.
# --------------------------------------------------------------------------------------------

import unittest

from knack.introspection import extract_args_from_signature
from knack.introspection import extract_full_summary_from_signature
from knack.introspection import option_descriptions


def documented(text):
    def command():
        pass
    command.__doc__ = text
    return command


class TestHelp(unittest.TestCase):
    def test_default_equality_is_not_called(self):
        class Sentinel:
            def __eq__(self, other):
                raise ValueError("Cannot compare")

        sentinel = Sentinel()
        args = dict(extract_args_from_signature(lambda value=sentinel: value))
        self.assertIs(args['value'].options['default'], sentinel)

    def test_explicit_empty_exclusions(self):
        args = dict(extract_args_from_signature(lambda self: self, excluded_params=[]))
        self.assertIn('self', args)

    def test_varargs_are_not_required_options(self):
        args = dict(extract_args_from_signature(lambda name, *items, **options: name))
        self.assertEqual(list(args), ['name'])

    def test_parameter_example_in_prose(self):
        op = documented('Use :param x: as a marker.')
        self.assertEqual(option_descriptions(op), {})
        self.assertEqual(extract_full_summary_from_signature(op), op.__doc__)

    def test_summary_with_return_only(self):
        op = documented('Make a list.\n:returns: items')
        self.assertEqual(extract_full_summary_from_signature(op), 'Make a list.')

    def test_raises_does_not_leak_into_help(self):
        op = documented(':param key: A key\n:raises ValueError: bad key')
        self.assertEqual(option_descriptions(op), {'key': 'A key'})

    def test_multiline_description_without_first_line(self):
        op = documented(':param str name:\n    Full name\n    of the user.')
        self.assertEqual(option_descriptions(op), {'name': 'Full name of the user.'})

    def test_type_role_and_colon_in_description(self):
        op = documented(':param :class:`pkg.Type` value: Default: none')
        self.assertEqual(option_descriptions(op), {'value': 'Default: none'})

    def test_malformed_empty_parameter(self):
        self.assertEqual(option_descriptions(documented(':param   : bad')), {})

    def test_keep_role_in_body(self):
        op = documented(':param value: See\n    :class:`Type`')
        self.assertEqual(option_descriptions(op), {'value': 'See :class:`Type`'})

    def test_colon_in_untyped_description(self):
        op = documented(':param name: Full name: optional')
        self.assertEqual(option_descriptions(op), {'name': 'Full name: optional'})
