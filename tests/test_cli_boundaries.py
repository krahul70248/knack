# --------------------------------------------------------------------------------------------
# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License. See License.txt in the project root for license information.
# --------------------------------------------------------------------------------------------

import io
import logging
import os
import tempfile
import unittest
from collections import OrderedDict
from contextlib import redirect_stdout
from unittest.mock import patch

from knack.completion import CLICompletion, CaseInsensitiveChoicesCompleter
from knack.log import CLILogging, CliLogLevel, _CustomStreamHandler
from knack.output import OutputProducer, format_json, format_yaml, _TableOutput, format_tsv
from knack.prompting import NoTTYException, verify_is_a_tty
from knack.util import CommandResultItem, ensure_dir, normalize_newlines
from tests.util import MockContext


class TestTerminal(unittest.TestCase):
    def test_file_is_not_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'file')
            open(path, 'w').close()
            with self.assertRaises(FileExistsError):
                ensure_dir(path)

    def test_mixed_line_endings(self):
        self.assertEqual(normalize_newlines('a\rb\r\nc'), 'a\nb\nc')

    def test_detached_input(self):
        with patch('sys.stdin', None), self.assertRaises(NoTTYException):
            verify_is_a_tty()

    def test_custom_level(self):
        handler = _CustomStreamHandler(0, '%(message)s', True)
        record = logging.LogRecord('test', 25, '', 1, 'message', (), None)
        self.assertEqual(handler.format(record), 'message')

    def test_positional_debug(self):
        logger = CLILogging('test', MockContext())
        self.assertEqual(logger._determine_log_level(['cmd', '--', '--debug']), CliLogLevel.WARNING)

    def test_numeric_choices(self):
        self.assertEqual(list(CaseInsensitiveChoicesCompleter([1, 10, 2])('1')), ['1', '10'])

    def test_quoted_completion(self):
        args = CLICompletion(MockContext()).get_completion_args(True, 'prog --name "one two"')
        self.assertEqual(args, ['--name', 'one two'])

    def test_incomplete_quote(self):
        args = CLICompletion(MockContext()).get_completion_args(True, 'prog --name "one two')
        self.assertEqual(args, ['--name', 'one two'])

    def test_empty_command_line_overrides_environment(self):
        with patch.dict(os.environ, {'COMP_LINE': 'prog previous'}):
            self.assertIsNone(CLICompletion(MockContext()).get_completion_args(True, ''))


class TestEncoding(unittest.TestCase):
    def test_json_list_subclass(self):
        class Items(list):
            pass

        self.assertEqual(format_json(CommandResultItem(Items([1]))), '[\n  1\n]\n')

    def test_yaml_bytes_in_ordered_mapping(self):
        obj = CommandResultItem(OrderedDict([('x', b'abc')]))
        self.assertEqual(format_yaml(obj), format_yaml(CommandResultItem({'x': b'abc'})))

    def test_default_stdout_encoding_error(self):
        output = io.BytesIO()
        with io.TextIOWrapper(output, encoding='ascii', write_through=True) as stream:
            with redirect_stdout(stream):
                OutputProducer(MockContext()).out(CommandResultItem(1), formatter=lambda _: 'aΩ')
            self.assertEqual(output.getvalue(), b'a')

    def test_keep_encodable_characters(self):
        output = io.BytesIO()
        with io.TextIOWrapper(output, encoding='latin1', write_through=True) as stream:
            OutputProducer(MockContext()).out(CommandResultItem(1), formatter=lambda _: 'éΩ', out_file=stream)
            self.assertEqual(output.getvalue(), 'é'.encode('latin1'))

    def test_table_numeric_header(self):
        self.assertEqual(_TableOutput()._auto_table_item({1: 'a'}), {'1': 'a'})

    def test_tsv_mixed_key_sort(self):
        self.assertEqual(format_tsv(CommandResultItem({'a': 1, 2: 2})), '2\t1\n')

    def test_numeric_sort_preserved(self):
        self.assertEqual(format_tsv(CommandResultItem({2: 2, 10: 1})), '2\t1\n')
