# Second Sight dev container: the pinned base image with one fix.
#
# The base image ships an apt source for Yarn whose signing key is missing
# (NO_PUBKEY 62D54FD4003F6525), so `apt-get update` exits 100. Dev container
# features (sshd) run apt-get during the image build, before post-create.sh,
# so the unused source must be gone here. Second Sight does not use Yarn.
# Signature checking is left fully on; no key is added and nothing else changes.
FROM mcr.microsoft.com/devcontainers/python:1-3.13-bookworm@sha256:0aa711e570b306c02946cdda67587ce8c65978dbb65691341cbcfd4854dfcfff

RUN rm -f /etc/apt/sources.list.d/yarn.list \
    && ! grep -rqs "dl.yarnpkg.com" /etc/apt/sources.list /etc/apt/sources.list.d/
