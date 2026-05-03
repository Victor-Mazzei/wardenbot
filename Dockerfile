# Use an official Python runtime as a parent image
FROM python:3.11-slim

# Set the working directory in the container
WORKDIR /app

# Copy the requirements file into the container
COPY requirements.txt .

# Install any needed packages specified in requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code into the container
COPY . .

# Environment variables will be loaded from the .env file or the environment
# We don't copy the .env file directly into the image for security, 
# but it can be mounted or provided via docker-compose

# Run bot.py when the container launches
CMD ["python", "bot.py"]
