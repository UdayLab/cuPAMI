# let python3 find twine, which is installed for this user
export PYTHONNOUSERSITE=

echo "Uninstall old cuPAMI version"
pip3 uninstall -y cupami

echo "Running setup"
python3 setup.py sdist bdist_wheel

echo "Uploading to test repository"
python3 -m twine upload --verbose --repository-url https://test.pypi.org/legacy/ dist/*

echo "Wait for 5 minute to update the repository"
sleep 60

echo "installing cuPAMI from the testPYPI"
python3 -m pip3 install --index-url https://test.pypi.org/simple/ --no-deps --verbose cupami

echo "Uploading cuPAMI to main PYPI repository"
python3 -m twine upload dist/*

echo "Deleting unnecessary files"
rm -rf dist/ cupami.egg-info/ build/


echo "Completed."
