#!/bin/sh
# Build cuPAMI, upload it to TestPyPI, check that it installs, then upload to PyPI.
#   sh uploadPYPI.sh
set -eu
cd "$(dirname "$0")"

version=$(sed -n "s/^ *version='\([^']*\)'.*/\1/p" setup.py)

echo "Uninstall old cuPAMI version"
python3 -m pip uninstall -y cupami

# Remove earlier builds so older releases are never uploaded.
rm -rf dist/ cupami.egg-info/ build/

echo "Running setup"
python3 setup.py sdist bdist_wheel

echo "Uploading to test repository"
python3 -m twine upload --verbose --repository-url https://test.pypi.org/legacy/ dist/*

echo "Wait for the test repository to update"
sleep 60

echo "Installing cuPAMI $version from TestPyPI"
python3 -m pip install --index-url https://test.pypi.org/simple/ --no-deps --no-cache-dir --verbose "cupami==$version"

echo "Uploading cuPAMI to main PyPI repository"
python3 -m twine upload dist/*

echo "Deleting unnecessary files"
rm -rf dist/ cupami.egg-info/ build/

echo "Completed."
