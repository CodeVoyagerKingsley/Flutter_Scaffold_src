#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Flutter_Scaffold - Flutter 专用脚手架生成器
从零到可跑的 MVVM 项目一条龙

版本: 1.1.0
作者: Kingsley|Kaixin9611
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="flutter_scaffold",
    version="1.2.0",
    author="Kingsley|Kaixin9611",
    author_email="1312144+KingsleyQi@user.noreply.gitee.com",
    description="Flutter 专用脚手架生成器 - 从零到可跑的 MVVM 项目一条龙",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/Kingsley/Flutter_Scaffold",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    include_package_data=True,
    package_data={
        "flutter_scaffold": [
            "templates/**/*",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Code Generators",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "flutter_scaffold = flutter_scaffold:main",
            "fsc = flutter_scaffold:main",
        ],
    },
    keywords="flutter scaffold mvvm code-generator scaffolding",
)