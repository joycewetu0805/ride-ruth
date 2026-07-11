"""
Rend les modules du backend importables par les tests
(`from pricing import ...`) quel que soit le répertoire d'exécution.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
