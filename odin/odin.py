import base64
import os
import requests
import subprocess
import click
import json
from pathlib import Path

config_file = Path(os.path.join(os.path.expanduser('~'), '.odin', 'config.json'))
if not config_file.parent.exists():
    config_file.parent.mkdir(parents=True)


BASE_URL = ''
TOKEN = ''
BASE_GITHUB_GITIGNORE_URL = 'https://raw.githubusercontent.com/github/gitignore/master/'


def read_config():
    global BASE_URL, TOKEN
    if config_file.exists():
        with config_file.open() as f:
            config = json.load(f)
            BASE_URL = config.get('BASE_URL')
            TOKEN = config.get('TOKEN')


def write_config(base_url=None, token=None):
    config = {
        'BASE_URL': base_url if base_url else BASE_URL,
        'TOKEN': token if token else TOKEN
    }
    with config_file.open('w') as f:
        json.dump(config, f, indent=4)


def make_get_request(url, **kwargs):
    headers = {
        'Authorization': f'Bearer {TOKEN}',
        'Content-Type': 'application/json'
    }
    response = requests.get(url, headers=headers, **kwargs)
    return response


def make_post_request(url, **kwargs):
    headers = {
        'Authorization': f'Bearer {TOKEN}',
        'Content-Type': 'application/json'
    }
    response = requests.post(url, headers=headers, **kwargs)
    return response


def create_project(project_path):
    parts = project_path.split('/')
    current_path = ''
    created_projects = []
    current_parent = None
    
    for idx, part in enumerate(parts):
        if part:
            current_path += f'/{part}' if current_path else part
            
            response = make_get_request(f'{BASE_URL}/~api/projects', params={'query': f'"Path" is "{current_path}"', 'offset': 0, 'count': 1})
            json_response = response.json()

            if len(json_response) > 0:
                project_id = json_response[0]['id']
                current_parent = project_id
            else:
                project_data = {
                    'parentId': current_parent,
                    'name': part,
                    'packManagement': False,
                    'issueManagement': False,
                    'timeTracking': False,
                    'codeManagement': False if idx < len(parts) - 1 else True,
                }
                
                create_response = make_post_request(f'{BASE_URL}/~api/projects', json=project_data)
                if create_response.status_code == 200:
                    print(f'Successfully created project: {current_path}')
                    created_projects.append(current_path)
                    current_parent = create_response.json()
                else:
                    print(f'Failed to create project: {current_path}, Error: {create_response.text}')
                    exit(1)

    return {'created': created_projects, 'id': current_parent}


def create_readme(project_id, project_name, branch='master'):
    content = base64.b64encode(bytes(f'# {project_name}\n', 'utf-8')).decode('utf-8')
    data = {
        "@type": "FileCreateOrUpdateRequest",
        "base64Content": content,
        "commitMessage": "Initial commit"
    }
    response = make_post_request(f'{BASE_URL}/~api/repositories/{project_id}/files/{branch}/README.md', json=data)
    if response.status_code == 200:
        return True
    return False


def get_clone_url(project_path):
    response = make_get_request(f'{BASE_URL}/~api/projects', params={'query': f'"Path" is "{project_path}"', 'offset': 0, 'count': 1})
    json_response = response.json()
    
    if len(json_response) > 0:
        project_id = json_response[0]['id']
        response = make_get_request(f'{BASE_URL}/~api/projects/{project_id}/clone-url')
        urls = response.json()
        if urls:
            if urls.get('ssh'):
                return urls['ssh']
            else:
                return urls['http']

    return None


def clone_project(clone_url):
    return subprocess.call(['git', 'clone', clone_url])


def check_config():
    if not BASE_URL or not TOKEN:
        return False
    return True


@click.group()
def cli():
    read_config()


@click.command(help="Create a project on OneDev and clone it locally")
@click.argument('project_path')
@click.option('--clone/--no-clone', default=True, help='Whether to clone the project after creating it.')
def create(project_path, clone):

    if not check_config():
        click.echo('Please run odin config to set configuration')
        exit(1)

    resp = create_project(project_path)
    created_projects = resp['created']
    project_id = resp['id']
    
    if created_projects:
        print('All projects have been successfully created:')
        for project in created_projects:
            print(f'- {project}')
    else:
        print('No projects were created.')
    
    if len(created_projects) > 0:
        project_name = created_projects[-1].split('/')[-1]
        if not create_readme(project_id, project_name):
            click.echo('Failed to create README.md file')
            exit(1)
        else:
            click.echo('README.md file created successfully')

    clone_url = get_clone_url(project_path)
    if clone and clone_url:
        if clone_project(clone_url) == 0:
            print('Project cloned successfully')
        else:
            print('Failed to clone project')
    elif clone_url:
        print(f'No cloning requested, but the project can be cloned using the following URL: {clone_url}')
    else:
        print('Failed to get clone URL')


@click.command(help="Clone a project from OneDev")
@click.argument('project_path')
def clone(project_path):
    if not check_config():
        click.echo('Please run odin config to set configuration')
        exit(1)

    clone_url = get_clone_url(project_path)
    if clone_url:
        if clone_project(clone_url) == 0:
            print('Project cloned successfully')
        else:
            print('Failed to clone project')
    else:
        print('Failed to get clone URL')


@click.command(help="Initialize git repo and send to OneDev")
@click.argument('project_path')
def init(project_path):
    if not check_config():
        click.echo('Please run odin config to set configuration')
        exit(1)

    if ".git" in os.listdir(os.getcwd()):
        click.echo('This directory is already a git repository. Please run this command in a new directory')
        exit(1)
    
    if len(os.listdir(os.getcwd())) == 0:
        click.echo('This directory is empty. Please add some files before running this command')
        exit(1)


    response = create_project(project_path)

    if response['created']:
        click.echo('Project created successfully')
    else:
        click.echo('Failed to create project (Project might already exist)')
        exit(1)
    
    clone_url = get_clone_url(project_path)
    
    return_code = subprocess.call(['git', 'init'])
    if return_code != 0:
        click.echo('Failed to initialize git repository')
        exit(1)
    
    return_code = subprocess.call(['git', 'remote', 'add', 'origin', clone_url])
    if return_code != 0:
        click.echo('Failed to add remote origin')
        exit(1)
    
    return_code = subprocess.call(['git', 'add', '.'])
    if return_code != 0:
        click.echo('Failed to add files to git')
        exit(1)
    
    return_code = subprocess.call(['git', 'commit', '-m', 'Initial commit'])
    if return_code != 0:
        click.echo('Failed to commit files')
        exit(1)
    
    return_code = subprocess.call(['git', 'push', '-u', 'origin', 'master'])
    if return_code != 0:
        click.echo('Failed to push to remote')
        exit(1)
    
    click.echo('Project initialized successfully')


@click.command(help="Add .gitignore file to the current directory")
@click.argument('language')
def gitignore(language):

    if os.path.exists('.gitignore'):
        click.echo('.gitignore file already exists in this directory')
        exit(1)

    try:
        response = requests.get(f'{BASE_GITHUB_GITIGNORE_URL}/{language.capitalize()}.gitignore')
    except:
        click.echo('Failed to fetch .gitignore file')
        exit(1)

    if response.status_code == 200:
        with open('.gitignore', 'w') as f:
            f.write(response.text)
        click.echo('.gitignore file created successfully')
    else:
        click.echo('Failed to create .gitignore file')


@click.group(help="Odin configuration")
def config():
    pass


@config.group()
def get():
    """Get configuration values."""
    pass

@get.command("base-url")
def get_base_url():
    """Get the base URL of the OneDev instance."""
    click.echo(BASE_URL)

@get.command("token")
def get_token():
    """Get the API token for the OneDev instance."""
    click.echo(TOKEN)
    

@click.command(help="Set configuration for odin")
@click.option('--base-url', help='The base URL of the OneDev instance')
@click.option('--token', help='The API token for the OneDev instance')
def set(base_url, token):
    global BASE_URL, TOKEN
    if base_url:
        BASE_URL = base_url
    if token:
        TOKEN = token
    
    write_config(base_url, token)

cli.add_command(create)
cli.add_command(clone)
cli.add_command(init)
cli.add_command(config)
cli.add_command(gitignore)
config.add_command(get)
config.add_command(set)
