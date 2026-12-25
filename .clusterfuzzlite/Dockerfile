# ClusterFuzzLite builds the Python Atheris fuzz target in tests/ in this image.
FROM gcr.io/oss-fuzz-base/base-builder-python:ubuntu-24-04@sha256:9916fa3d1ec93eec1b84decf5532027126e7c43db0d983d4d46bd84e323e4f79
COPY . /src/scoop-bucket
WORKDIR /src/scoop-bucket
COPY .clusterfuzzlite/build.sh /src/
