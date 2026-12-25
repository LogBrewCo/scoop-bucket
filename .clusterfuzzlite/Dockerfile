# ClusterFuzzLite builds the Python Atheris fuzz target in tests/ in this image.
FROM gcr.io/oss-fuzz-base/base-builder-python:ubuntu-24-04@sha256:a90e015e403ee65634d35172325978698c2547af67d04d1dc2fd92b621da8059
COPY . /src/scoop-bucket
WORKDIR /src/scoop-bucket
COPY .clusterfuzzlite/build.sh /src/
