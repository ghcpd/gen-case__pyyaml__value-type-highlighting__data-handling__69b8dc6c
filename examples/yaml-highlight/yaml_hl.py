#!/usr/bin/python

import yaml, codecs, sys, os.path, optparse, re
from yaml.emitter import ScalarAnalysis

# Category priority weights for marker ordering.
# Higher priority categories are processed first when markers overlap.
CATEGORY_WEIGHTS = {
    'structural': 3,
    'delimiter': 2,
    'content': 1,
    'generic': 0,
}

# Patterns for classifying scalar value types during highlighting.
# These mirror the resolver patterns but are used for display classification.
VALUE_TYPE_PATTERNS = {
    'boolean': re.compile(
        r'^(?:yes|Yes|YES|no|No|NO'
        r'|true|True|TRUE|false|False|FALSE'
        r'|on|On|ON|off|Off|OFF)$'),
    'null': re.compile(r'^(?:~|null|Null|NULL|)$'),
    'integer': re.compile(
        r'^(?:[-+]?0b[0-1_]+'
        r'|[-+]?0[0-7_]+'
        r'|[-+]?(?:0|[1-9][0-9_]*)'
        r'|[-+]?0x[0-9a-fA-F_]+)$'),
    'float': re.compile(
        r'^(?:[-+]?(?:[0-9][0-9_]*)\.[0-9_]*(?:[eE][-+][0-9]+)?'
        r'|\.[0-9][0-9_]*(?:[eE][-+][0-9]+)?'
        r'|[-+]?\.(?:inf|Inf|INF)'
        r'|\.(?:nan|NaN|NAN))$'),
}


def classify_scalar_value(value):
    """Classify a plain scalar value into its YAML type for highlighting."""
    for type_name, pattern in VALUE_TYPE_PATTERNS.items():
        if pattern.match(value):
            return type_name
    return 'string'

class Style:

    def __init__(self, header=None, footer=None,
            tokens=None, events=None, replaces=None,
            categories=None, value_types=None):
        self.header = header
        self.footer = footer
        self.replaces = replaces
        self.substitutions = {}
        self.category_substitutions = {}
        self.value_type_substitutions = {}
        for domain, Class in [(tokens, 'Token'), (events, 'Event')]:
            if not domain:
                continue
            for key in domain:
                name = ''.join([part.capitalize() for part in key.split('-')])
                cls = getattr(yaml, '%s%s' % (name, Class))
                value = domain[key]
                if not value:
                    continue
                start = value.get('start')
                end = value.get('end')
                if start:
                    self.substitutions[cls, -1] = start
                if end:
                    self.substitutions[cls, +1] = end
        if categories:
            for cat_name, cat_value in categories.items():
                if not cat_value:
                    continue
                start = cat_value.get('start')
                end = cat_value.get('end')
                if start:
                    self.category_substitutions[cat_name, -1] = start
                if end:
                    self.category_substitutions[cat_name, +1] = end
        if value_types:
            for vt_name, vt_value in value_types.items():
                if not vt_value:
                    continue
                start = vt_value.get('start')
                end = vt_value.get('end')
                if start:
                    self.value_type_substitutions[vt_name, -1] = start
                if end:
                    self.value_type_substitutions[vt_name, +1] = end

    def __setstate__(self, state):
        self.__init__(**state)

    def classify_scalar_style(self, token):
        """Classify a scalar token's quoting style using the emitter's
        analysis logic.  Returns one of: 'plain', 'single-quoted',
        'double-quoted', 'literal', 'folded', or 'unknown'."""
        if not hasattr(token, 'style') or not hasattr(token, 'value'):
            return 'unknown'
        style = getattr(token, 'style', None)
        if style is None or style == '':
            return 'plain'
        style_map = {
            "'": 'single-quoted',
            '"': 'double-quoted',
            '|': 'literal',
            '>': 'folded',
        }
        return style_map.get(style, 'unknown')

yaml.add_path_resolver(u'tag:yaml.org,2002:python/object:__main__.Style',
        [None], dict)
yaml.add_path_resolver(u'tag:yaml.org,2002:pairs',
        [None, u'replaces'], list)

class YAMLHighlight:

    def __init__(self, options):
        config = yaml.full_load(file(options.config, 'rb').read())
        self.style = config[options.style]
        if options.input:
            self.input = file(options.input, 'rb')
        else:
            self.input = sys.stdin
        if options.output:
            self.output = file(options.output, 'wb')
        else:
            self.output = sys.stdout

    def highlight(self):
        input = self.input.read()
        if input.startswith(codecs.BOM_UTF16_LE):
            input = unicode(input, 'utf-16-le')
        elif input.startswith(codecs.BOM_UTF16_BE):
            input = unicode(input, 'utf-16-be')
        else:
            input = unicode(input, 'utf-8')
        substitutions = self.style.substitutions
        category_subs = self.style.category_substitutions
        value_type_subs = self.style.value_type_substitutions
        tokens = yaml.scan(input)
        events = yaml.parse(input)
        markers = []
        scalar_styles = {}
        scalar_value_types = {}
        number = 0
        for token in tokens:
            number += 1
            if token.start_mark.index != token.end_mark.index:
                cls = token.__class__
                cat = cls.get_category()
                cat_weight = CATEGORY_WEIGHTS.get(cat, 0)
                # Track scalar quoting styles and value types
                if isinstance(token, yaml.ScalarToken):
                    style_name = self.style.classify_scalar_style(token)
                    scalar_styles[token.start_mark.index] = style_name
                    if token.plain:
                        vtype = classify_scalar_value(token.value)
                        scalar_value_types[token.start_mark.index] = vtype
                        # Apply value-type-specific substitutions for plain scalars
                        if (vtype, -1) in value_type_subs:
                            markers.append([token.start_mark.index, +3, number,
                                           value_type_subs[vtype, -1]])
                        if (vtype, +1) in value_type_subs:
                            markers.append([token.end_mark.index, -3, number,
                                           value_type_subs[vtype, +1]])
                if (cls, -1) in substitutions:
                    markers.append([token.start_mark.index, +2, number, substitutions[cls, -1]])
                elif (cat, -1) in category_subs:
                    markers.append([token.start_mark.index, +2, number + cat_weight, category_subs[cat, -1]])
                if (cls, +1) in substitutions:
                    markers.append([token.end_mark.index, -2, number, substitutions[cls, +1]])
                elif (cat, +1) in category_subs:
                    markers.append([token.end_mark.index, -2, number + cat_weight, category_subs[cat, +1]])
        self.scalar_styles = scalar_styles
        self.scalar_value_types = scalar_value_types
        number = 0
        for event in events:
            number += 1
            cls = event.__class__
            if (cls, -1) in substitutions:
                markers.append([event.start_mark.index, +1, number, substitutions[cls, -1]])
            if (cls, +1) in substitutions:
                markers.append([event.end_mark.index, -1, number, substitutions[cls, +1]])
        markers.sort()
        markers.reverse()
        chunks = []
        position = len(input)
        for index, weight1, weight2, substitution in markers:
            if index < position:
                chunk = input[index:position]
                for substring, replacement in self.style.replaces:
                    chunk = chunk.replace(substring, replacement)
                chunks.append(chunk)
                position = index
            chunks.append(substitution)
        chunks.reverse()
        result = u''.join(chunks)
        if self.style.header:
            self.output.write(self.style.header)
        self.output.write(result.encode('utf-8'))
        if self.style.footer:
            self.output.write(self.style.footer)

if __name__ == '__main__':
    parser = optparse.OptionParser()
    parser.add_option('-s', '--style', dest='style', default='ascii',
            help="specify the highlighting style", metavar='STYLE')
    parser.add_option('-c', '--config', dest='config',
            default=os.path.join(os.path.dirname(sys.argv[0]), 'yaml_hl.cfg'),
            help="set an alternative configuration file", metavar='CONFIG')
    parser.add_option('-i', '--input', dest='input', default=None,
            help="set the input file (default: stdin)", metavar='FILE')
    parser.add_option('-o', '--output', dest='output', default=None,
            help="set the output file (default: stdout)", metavar='FILE')
    (options, args) = parser.parse_args()
    hl = YAMLHighlight(options)
    hl.highlight()

