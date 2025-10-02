# Odin - A CLI tool to interact with OneDev

Odin is a command-line interface (CLI) tool that allows you to create projects on OneDev and clone them locally. It also includes functionality for initializing git repositories and adding .gitignore files

## Features

- Create projects on OneDev
- Clone projects from OneDev
- Initialize git repositories and push them to OneDev
- Add .gitignore files

## Installation

You can install Odin using pip. Run the following command in your terminal:

```bash
pip install .
```

## Configure

Before using Odin, you need to configure it with your OneDev server URL and API token. You can do this by running:

```bash
odin config set --base-url <your-one-dev-server-url> --token <your-one-dev-api-token>
```
You can retrieve your configuration using:

```bash
odin config get base-url
```
```bash
odin config get token
```

## To create an API token in OneDev:
1. Log in to your OneDev instance.
2. Click on your profile picture in the top-right corner and select "Access Tokens".
3. Click on "Create New", provide a name and select owner permissions, you can also set an expiration date.
4. Click "Save" and copy the generated token.

## Usage

To create a new project on OneDev and clone it locally, use the following command:

```bash
odin create <project-path>
```
Replace `<project-path>` with the desired path for your project (e.g., `my-group/my-project`).

To clone an existing project from OneDev, use:

```bash
odin clone <project-path>
```
Replace `<project-path>` with the path of the project you want to clone.

To initialize a git repository in the current directory and send it to OneDev, use:

```bash
odin init <project-path>
```
Replace `<project-path>` with the desired path for your project on OneDev.

To add a .gitignore file to your project, use:

```bash
odin gitignore <template>
```
Replace `<template>` with the desired .gitignore template (e.g., Python, Node, Java).