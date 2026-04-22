
class Token(object):
    category = 'generic'

    def __init__(self, start_mark, end_mark):
        self.start_mark = start_mark
        self.end_mark = end_mark
    def __repr__(self):
        attributes = [key for key in self.__dict__
                if not key.endswith('_mark')]
        attributes.sort()
        arguments = ', '.join(['%s=%r' % (key, getattr(self, key))
                for key in attributes])
        return '%s(%s)' % (self.__class__.__name__, arguments)

    @classmethod
    def get_category(cls):
        """Return the token category for classification-based styling."""
        return cls.category

#class BOMToken(Token):
#    id = '<byte order mark>'

class DirectiveToken(Token):
    id = '<directive>'
    category = 'structural'
    def __init__(self, name, value, start_mark, end_mark):
        self.name = name
        self.value = value
        self.start_mark = start_mark
        self.end_mark = end_mark

class DocumentStartToken(Token):
    id = '<document start>'
    category = 'structural'

class DocumentEndToken(Token):
    id = '<document end>'
    category = 'structural'

class StreamStartToken(Token):
    id = '<stream start>'
    category = 'structural'
    def __init__(self, start_mark=None, end_mark=None,
            encoding=None):
        self.start_mark = start_mark
        self.end_mark = end_mark
        self.encoding = encoding

class StreamEndToken(Token):
    id = '<stream end>'
    category = 'structural'

class BlockSequenceStartToken(Token):
    id = '<block sequence start>'
    category = 'structural'

class BlockMappingStartToken(Token):
    id = '<block mapping start>'
    category = 'structural'

class BlockEndToken(Token):
    id = '<block end>'
    category = 'structural'

class FlowSequenceStartToken(Token):
    id = '['
    category = 'delimiter'

class FlowMappingStartToken(Token):
    id = '{'
    category = 'delimiter'

class FlowSequenceEndToken(Token):
    id = ']'
    category = 'delimiter'

class FlowMappingEndToken(Token):
    id = '}'
    category = 'delimiter'

class KeyToken(Token):
    id = '?'
    category = 'delimiter'

class ValueToken(Token):
    id = ':'
    category = 'delimiter'

class BlockEntryToken(Token):
    id = '-'
    category = 'delimiter'

class FlowEntryToken(Token):
    id = ','
    category = 'delimiter'

class AliasToken(Token):
    id = '<alias>'
    category = 'content'
    def __init__(self, value, start_mark, end_mark):
        self.value = value
        self.start_mark = start_mark
        self.end_mark = end_mark

class AnchorToken(Token):
    id = '<anchor>'
    category = 'content'
    def __init__(self, value, start_mark, end_mark):
        self.value = value
        self.start_mark = start_mark
        self.end_mark = end_mark

class TagToken(Token):
    id = '<tag>'
    category = 'content'
    def __init__(self, value, start_mark, end_mark):
        self.value = value
        self.start_mark = start_mark
        self.end_mark = end_mark

class ScalarToken(Token):
    id = '<scalar>'
    category = 'content'
    def __init__(self, value, plain, start_mark, end_mark, style=None):
        self.value = value
        self.plain = plain
        self.start_mark = start_mark
        self.end_mark = end_mark
        self.style = style

