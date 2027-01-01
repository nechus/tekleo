#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#	Copyright 2013, Marten de Vries
#	Copyright 2026, Nelson Álvarez Sáez
#
#	This file is part of Tekleo.
#
#	Tekleo is free software: you can redistribute it and/or modify
#	it under the terms of the GNU General Public License as published by
#	the Free Software Foundation, either version 3 of the License, or
#	(at your option) any later version.
#
#	Tekleo is distributed in the hope that it will be useful,
#	but WITHOUT ANY WARRANTY; without even the implied warranty of
#	MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#	GNU General Public License for more details.
#
#	You should have received a copy of the GNU General Public License
#	along with Tekleo.  If not, see <http://www.gnu.org/licenses/>.

"""A JSON module that dumps collections.abc.Mapping and collections.abc.Sequence
   inheriting objects too. It's meant to be used next to, not instead
   of, the builtin json module. (And that's why it only implements a
   subset of functions)

"""

import json
import collections, collections.abc

class _Dumper(object):
	def _abcToStandardTypes(self, obj):
		if isinstance(obj, collections.abc.Mapping):
			return dict(obj)
		elif isinstance(obj, collections.abc.Sequence):
			return list(obj)
		if self._default:
			return self._default(obj)
		raise TypeError("Couldn't convert '%s' to JSON." % obj)

	def dumps(self, obj, default=None, **kwargs):
		self._default = default
		return json.dumps(obj, default=self._abcToStandardTypes, **kwargs)

dumps = _Dumper().dumps
