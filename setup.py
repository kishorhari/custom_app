from setuptools import setup, find_packages

with open("requirements.txt") as f:
	install_requires = f.read().strip().split("\n")

# get version from __version__ variable in aksum/__init__.py
from aksum import __version__ as version

setup(
	name="aksum",
	version=version,
	description="Aksum Core Application",
	author="Aksum Trademart Pvt Ltd",
	author_email="co-founder@aksum.co.in",
	packages=find_packages(),
	zip_safe=False,
	include_package_data=True,
	install_requires=install_requires
)
