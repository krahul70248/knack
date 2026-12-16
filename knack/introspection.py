# --------------------------------------------------------------------------------------------
# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License. See License.txt in the project root for license information.
# --------------------------------------------------------------------------------------------

""" Utility file for introspection.
"""

import inspect
import re

from .arguments import CLICommandArgument


# Only field lists at the start of a line delimit command help. A Sphinx
# role such as :class:`Name` may occur inside a type or description.
_FIELD = re.compile(r'^\s*:(?:param|type|returns?|rtype|raises?|except|yields?)(?:\s|:)')
_PARAM = re.compile(r'^\s*:param\s+(?:(?:[^:\n]|:[\w.]+:`[^`]*`)+?\s+)?(\*{0,2}[\w-]+)\s*:(.*)$')


def extract_full_summary_from_signature(operation):
    """ Extract the summary from the docstring of the command. """
    summary = []
    for line in (inspect.getdoc(operation) or '').splitlines():
        if _FIELD.match(line):
            break
        summary.append(line)
    return ' '.join(summary).rstrip()


def option_descriptions(operation):
    """ Extract parameter help from docstring of the command. """
    descriptions = {}
    name = None
    for line in (inspect.getdoc(operation) or '').splitlines():
        match = _PARAM.match(line)
        if match:
            name = match.group(1).lstrip('*')
            descriptions[name] = match.group(2).strip()
        elif _FIELD.match(line):
            name = None
        elif name and line.strip():
            descriptions[name] = (descriptions[name] + ' ' + line.strip()).strip()
    return descriptions


def extract_args_from_signature(operation, excluded_params=None):
    """ Extracts basic argument data from an operation's signature and docstring
        excluded_params: List of params to ignore and not extract. By default we ignore ['self', 'kwargs'].
    """
    sig = inspect.signature(operation)
    args = sig.parameters

    arg_docstring_help = option_descriptions(operation)
    if excluded_params is None:
        excluded_params = ['self', 'kwargs']

    for arg_name, parameter in args.items():
        if arg_name in excluded_params or parameter.kind in (inspect.Parameter.VAR_POSITIONAL,
                                                             inspect.Parameter.VAR_KEYWORD):
            continue
        default = parameter.default
        required = default is inspect.Parameter.empty
        action = 'store_' + str(not default).lower() if isinstance(default, bool) else None
        command_argument_default = None if required else default
        options_list = ['--' + arg_name.replace('_', '-')]
        help_str = arg_docstring_help.get(arg_name)

        yield (arg_name, CLICommandArgument(arg_name,
                                            options_list=options_list,
                                            required=required,
                                            default=command_argument_default,
                                            help=help_str,
                                            action=action))
