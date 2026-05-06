from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="codepilo",
    version="0.1.0",
    author="zhe50660-coder",
    author_email="zhe50660@gmail.com",
    description="AI Coding Agent powered by Xiaomi MiMo — understand projects at scale, review with depth, and ship with confidence.",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/zhe50660-coder/CodePilo",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Artificial Intelligence",
    ],
    python_requires=">=3.10",
    install_requires=[
        "openai>=1.50.0",
        "tree-sitter>=0.21.0",
        "tree-sitter-python>=0.21.0",
        "networkx>=3.2",
        "click>=8.1.7",
        "rich>=13.7.0",
        "python-dotenv>=1.0.0",
        "tiktoken>=0.7.0",
    ],
    entry_points={
        "console_scripts": [
            "codepilo=codepilo.cli:main",
        ],
    },
)
