# PARCS Python

This project provides a Python implementation of PARCS (Parallel Computing System) with a user interface for image processing tasks, such as applying the Sobel filter.

You can browse the PDF version of the documentation [here](https://git.sr.ht/~hummer12007/parcs-python/tree/master/parcs-python.pdf).  
A Docker image is available [here](https://hub.docker.com/r/hummer12007/parcs-node/).

---

## Setup Instructions

### 1. Create a Virtual Environment

To isolate dependencies, create and activate a Python virtual environment:

```bash
python -m venv venv
source venv/bin/activate   # On Windows, use: venv\Scripts\activate
```

2. Install Dependencies
   Install the required Python packages listed in requirements.txt:
   ```bash
   pip install -r requirements.txt
   ```

The requirements.txt file includes dependencies such Pillow. Ensure you have this file in your project directory.

## Google Cloud deployment tutorial

### Preparation

1. Install Google Cloud SDK
2. Login to gcloud: `gcloud auth login`
3. Create a project: `gcloud projects create project-name`. You need to invent your own cute project name here.
4. Select the project: `gcloud config set project parcs-name`.
5. You need to enable Cloud and Billing API using Google Cloud Console here (you will be prompted to do so later otherwise).
6. Set region and zone: `gcloud config set compute/zone europe-north1-a`, `gcloud config set compute/region europe-north1`.
7. Configure firewall: `gcloud compute  firewall-rules create allow-all --direction=INGRESS --priority=1000 --network=default --action=ALLOW --rules=all --source-ranges=0.0.0.0/0`

### Instance creation

1. Create the master instance: `gcloud compute instancescreate-with-container master--container-image=registry.hub.docker.com/hummer12007/parcs-node--container-env PARCS_ARGS="master"`

Example output:

```
NAME    ZONE             MACHINE_TYPE   PREEMPTIBLE  INTERNAL_IP  EXTERNAL_IP    STATUS
master  europe-north1-a  n1-standard-1               10.166.0.2   35.228.130.74  RUNNING
```

You need to record the external IP, it will be referred to as `$MASTER_IP` later.

2. Create the workers (you can create as many as you wish): `gcloud compute instances create-with-container worker1 worker2 worker3--container-image=registry.hub.docker.com/hummer12007/parcs-node--container-env PARCS_ARGS="worker 10.166.0.2"`

3. The PARCS web interface will be available at http://$MASTER_IP:8080

4. Running the Application
   Encode an image
   Run the ui.py script to encode an image for processing:
   ```bash
   python ui.py
   ```
   This script uses tkinter to open a file dialog for selecting an image.

The selected image will be encoded (e.g., to base64) for submission to the PARCS system.

Follow the UI prompts to select and encode the image, then note the encoded output for the next step.
Submit a job via the PARCS web interface

### Job Execution

Navigate to the PARCS web interface at http://$MASTER_IP:8080.

Click Add Job.

Enter a job name.

Select sobel_solution.py as the script.

Input the encoded image from the previous step.

Submit the job and wait for it to execute.

Monitor job execution

Check the web interface for job status and results. The Sobel filter will be applied to the image, and the output will be available once processing is complete.
