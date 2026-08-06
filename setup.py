from setuptools import find_packages, setup

setup(
    name="intent-aware-lfqa",
    version="1.0.0",
    description="Improving Attributed Long-form Question Answering with Intent Awareness",
    url="https://github.com/allenai/intent-aware-lfqa",
    license="Apache-2.0",
    packages=find_packages(include=["scholarqa", "scholarqa.*"]),
    python_requires=">=3.9",
)
