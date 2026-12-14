import datetime
import os
import sys
import unittest
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.realpath(os.path.join(script_dir, '..', '..', '..', '..')))
sys._called_from_test = True

import eos.config  # noqa: E402

eos.config.gamedata_connectionstring = 'sqlite:///:memory:'
import eos.events  # noqa: E402, F401
from eos.db import saveddata_meta  # noqa: E402
from eos.saveddata.character import Character  # noqa: E402
from eos.saveddata.ssocharacter import SsoCharacter  # noqa: E402


class TestHandledSsoCharacterList(unittest.TestCase):

    def setUp(self):
        self.engine = create_engine('sqlite:///:memory:')
        saveddata_meta.create_all(self.engine)

    def tearDown(self):
        self.engine.dispose()

    def _make_sso(self, char_id, name):
        sso = SsoCharacter(char_id, name, 'client-hash', 'Tranquility', 'acc', 'ref')
        sso.accessTokenExpires = datetime.datetime.now()
        return sso

    def test_reattaching_same_sso_character_does_not_fail_unique_constraint(self):
        with (
            patch.object(Character, 'getSkillList', return_value=[]),
            Session(self.engine, expire_on_commit=False) as session,
        ):
            char = Character('Pilot')
            sso = self._make_sso(1001, 'Pilot')
            session.add_all((char, sso))
            char.setSsoCharacter(sso, 'client-hash')
            session.commit()

            char.setSsoCharacter(sso, 'client-hash')
            session.commit()
            self.assertIs(char.getSsoCharacter('client-hash'), sso)

    def test_replacing_sso_character_with_same_client_hash(self):
        with (
            patch.object(Character, 'getSkillList', return_value=[]),
            Session(self.engine, expire_on_commit=False) as session,
        ):
            char = Character('Pilot')
            sso1 = self._make_sso(1001, 'Pilot')
            sso2 = self._make_sso(1002, 'Pilot Alt')
            session.add_all((char, sso1, sso2))
            char.setSsoCharacter(sso1, 'client-hash')
            session.commit()

            char.setSsoCharacter(sso2, 'client-hash')
            session.commit()
            self.assertIs(char.getSsoCharacter('client-hash'), sso2)


if __name__ == '__main__':
    unittest.main()
