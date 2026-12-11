# 1. Basic Linux commands
# Command	Purpose
from ast import Or


pwd	Show current directory
ls	List files and folders
ls -la	Show all files, including hidden files
cd folder_name	Enter a directory
cd ..	Go to parent directory
cd ~	Go to home directory
mkdir myfolder	Create a directory
touch file.py	Create an empty file
cat file.txt	Display file contents
clear	Clear terminal
whoami	Show current user

# 2. File and directory commands
# Command	Purpose
cp file.txt backup.txt	Copy a file
mv old.txt new.txt	Rename or move a file
rm file.txt	Delete a file
rm -r folder	Delete a directory and contents
find . -name "*.py"	Find Python files
grep "error" app.log	Search for text
head -n 10 file.txt	Show first 10 lines
tail -f app.log	Monitor a log file continuously

# Warning: rm -rf folder deletes files recursively without prompting. Use it carefully.

# 3. Python and FastAPI commands
# Check Python version
python3 --version

# Create a virtual environment
python3 -m venv venv

# Activate the environment
source venv/bin/activate

# Install packages
pip install fastapi uvicorn

# Run a FastAPI application
uvicorn main:app --reload

# Install dependencies from requirements.txt
pip install -r requirements.txt

# Save installed dependencies
pip freeze > requirements.txt

# Deactivate virtual environment
deactivate

# 4. Git commands
HEAD → you are currently at this commit.
main → your local main branch is at this commit.

# Configure username email -  
git config --global user.name "Your Name"
git config --global user.email "your@email.com"
git clone https://github.com/user/repo.git #Clone Existing Repository
git checkout -b feature-login
git status
git add .
git commit -m "Initial commit"
git pull origin main
git push origin main
git branch
git switch -c feature/new-api
git log --oneline
git log -1 → shows your latest commit.

# 5. Linux permissions and processes
# Command	Purpose
chmod +x script.sh	Make a script executable
ps aux	List running processes
top	Monitor system processes
kill PID	Stop a process
df -h	Check disk space
free -h	Check memory usage
du -sh folder/	Check directory size
sudo command	Run a command with elevated privileges

# 6. Docker commands
docker --version
docker ps # Check whether Docker is running
docker ps -a
docker images
docker build -t myapp .
docker run -p 8000:8000 myapp
docker logs CONTAINER_ID
docker compose up -d
docker compose down
docker stop ecommerce-pgadmin # to stop
docker start ecommerce-pgadmin # to start

# Download the pgvector-enabled PostgreSQL image
docker pull pgvector/pgvector:pg16

# Start PostgreSQL
docker run --name eaiirp-postgres `
  -e POSTGRES_USER=eaiirp_user `
  -e POSTGRES_PASSWORD=eaiirp_dev_password `
  -e POSTGRES_DB=eaiirp_db `
  -p 5432:5432 `
  -d postgres:16

# to check DB rediness - docker exec eaiirp-postgres pg_isready -U eaiirp_user -d eaiirp_db
1. How to save changes in vi
After editing the file, follow these steps:
1. Press Esc to exit insert mode.
2. Type :w and press Enter to save changes.
3. Type :q and press Enter to exit.
Shortcut to save and exit directly:
:wq
Press Esc, type :wq, and press Enter.

Other useful commands:
Command	Purpose
:w	Save file
:q	Exit editor
:wq	Save and exit
:q!	Exit without saving changes
i	Start inserting/editing text
Esc	Return to command mode
dd	Delete the current line
u	Undo last change

2. How to view the file
After exiting vi, run:
cat requirments.txt

To view the file one screen at a time:
less requirments.txt

Press q to exit less.

To edit the file again:
vi requirments.txt

file view it using:
cat requirements.txt

# 7. Linux commands on Windows
Since you're working in Windows PowerShell, you can use Linux commands through WSL (Windows Subsystem for Linux) or Git Bash.
To check whether WSL is installed:
wsl --status

To enter your Linux environment:
wsl

# =======================================================================================

# Create versioned API and repository folders
mkdir app\api\v1 -Force
mkdir app\repositories -Force

# Create Python package files
New-Item app\api\v1\__init__.py -ItemType File -Force
New-Item app\repositories\__init__.py -ItemType File -Force

# Create incident implementation files
New-Item app\schemas\incident.py -ItemType File -ForkContext

# Check your active Python environment
python -c "import sys; print(sys.executable)"

# Install Python dependencies
python -m pip install sqlalchemy alembic "psycopg[binary]" python-dotenv

# install Py DB package - 
python -m pip install sqlalchemy alembic "psycopg[binary]" python-dotenv
# to verify - 
python -m pip show sqlalchemy alembic psycopg python-dotenv
# to verify sqlalchemy & others  -
python -c "import sqlalchemy, alembic, psycopg, dotenv; print('Database dependencies OK')"

# Run this dependency check:
(.venv) PS E:\git_ny_project\enterprise-ai-incident-intelligence> python -c "import sqlalchemy, alembic, psycopg, dotenv, fastapi; print('All dependencies are available')"
op- All dependencies are available
# Now verify the database connection:
(.venv) PS E:\git_ny_project\enterprise-ai-incident-intelligence> python -c "from sqlalchemy import text; from app.core.database import engine; print(engine.connect().execute(text('SELECT 1')).scalar())"
op - 1

# FastAPI requires python-multipart to process multipart file uploads.
pip install python-multipart
pip show python-multipart

# Upgrade all python dependency 
python.exe -m pip install --upgrade pip

## Run Locally
python -m uvicorn app.main:app --reload
uvicorn app.main:app --reload

## Run Tests
python -m pytest -v
venv\Scripts\Activate.ps1

==============================================================
# Ollama
ollama --version - Ollama installed.
ollama list - Models available locally.
ollama ps - Models currently loaded in memoryview
ollama serve - Ollama is running

# Take the model name from ollama list.
ollama run llama3.2:1b
ollama run qwen2.5:3b
# Then enter:  Explain the meaning of a production server incident in two sentences.
/bye - Exit

==============================================================
# check available space on E drive:
Get-PSDrive E or Get-PSDrive -PSProvider FileSystem
# hardware check
Get-CimInstance Win32_ComputerSystem |
Select-Object TotalPhysicalMemory
  Or
Select-Object @{N='RAM_GB';E={[math]::Round($_.TotalPhysicalMemory / 1GB, 2)}}  

Get-CimInstance Win32_Processor | Select-Object Name

# Free up C drive space
Get-ChildItem C:\Users\natha -Force |
Sort-Object {
    if ($_.PSIsContainer) {
        (Get-ChildItem $_.FullName -Recurse -File -ErrorAction SilentlyContinue |
        Measure-Object Length -Sum).Sum
    } else {
        $_.Length
    }
} -Descending |
Select-Object -First 15 Name

# Find the largest folders
$paths = @(
    "$env:USERPROFILE\AppData",
    "$env:USERPROFILE\.ollama",
    "$env:USERPROFILE\.docker",
    "$env:USERPROFILE\Downloads",
    "$env:USERPROFILE\.gradle",
    "$env:USERPROFILE\.cache",
    "$env:OneDrive"
)

foreach ($path in $paths) {
    if (Test-Path $path) {
        $size = (Get-ChildItem $path -Recurse -File -Force -ErrorAction SilentlyContinue |
                 Measure-Object Length -Sum).Sum

        [PSCustomObject]@{
            Folder = $path
            SizeGB = [math]::Round($size / 1GB, 2)
        }
    }
} | Sort-Object SizeGB -Descending

# If PowerShell reports a syntax error at the final pipeline, use:
$result = foreach ($path in $paths) {
    if (Test-Path $path) {
        $size = (Get-ChildItem $path -Recurse -File -Force -ErrorAction SilentlyContinue |
                 Measure-Object Length -Sum).Sum

        [PSCustomObject]@{
            Folder = $path
            SizeGB = [math]::Round($size / 1GB, 2)
        }
    }
}

$result | Sort-Object SizeGB -Descending

# Inspect AppData before cleaning
$folders = @(
    "$env:USERPROFILE\AppData\Local",
    "$env:USERPROFILE\AppData\Roaming",
    "$env:USERPROFILE\AppData\LocalLow"
)

foreach ($folder in $folders) {
    $size = (
        Get-ChildItem $folder -Recurse -File -Force -ErrorAction SilentlyContinue |
        Measure-Object Length -Sum
    ).Sum

    [PSCustomObject]@{
        Folder = Split-Path $folder -Leaf
        SizeGB = [math]::Round($size / 1GB, 2)
    }
}

# Check Docker storage
docker system df

# Inspect LocalLow first

$root = "$env:USERPROFILE\AppData\LocalLow"

$results = foreach ($dir in Get-ChildItem -LiteralPath $root -Directory -Force) {

    $bytes = (
        Get-ChildItem -LiteralPath $dir.FullName -File -Recurse -Force -ErrorAction SilentlyContinue |
        Measure-Object -Property Length -Sum
    ).Sum

    [PSCustomObject]@{
        Folder = $dir.Name
        SizeGB = [math]::Round($bytes / 1GB, 2)
    }
}

$results | Sort-Object SizeGB -Descending | Format-Table -AutoSize


# Inspect Local as well
$root = "$env:USERPROFILE\AppData\Local"

$results = foreach ($dir in Get-ChildItem -LiteralPath $root -Directory -Force) {
    $bytes = (
        Get-ChildItem -LiteralPath $dir.FullName -File -Recurse -Force -ErrorAction SilentlyContinue |
        Measure-Object Length -Sum
    ).Sum

    [PSCustomObject]@{
        Folder = $dir.Name
        SizeGB = [math]::Round($bytes / 1GB, 2)
    }
}

$results | Sort-Object SizeGB -Descending | Select-Object -First 15 | Format-Table -AutoSize

# Now remove all heavy files after this 
# Clear Windows temporary files

# Current user's temporary files
Get-ChildItem "$env:TEMP" -File -Recurse -Force -ErrorAction SilentlyContinue |
    Remove-Item -Force -ErrorAction SilentlyContinue

# Windows temporary files
Get-ChildItem "C:\Windows\Temp" -File -Recurse -Force -ErrorAction SilentlyContinue |
    Remove-Item -Force -ErrorAction SilentlyContinue

Write-Host "Temporary file cleanup completed."

# Clean Python and npm caches
python -m pip cache purge
npm cache clean --force

# Check available disk space
Get-PSDrive C
df -h

==========================================================