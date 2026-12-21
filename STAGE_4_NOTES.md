# Stage 4: the service in a Docker container

## What changed
| File | Job |
|---|---|
| `Dockerfile` | The recipe: start from a small Linux with Python 3.13, install the packages, copy the code and data, run the web service |
| `requirements-api.txt` | Only the packages the service needs, with exact versions, so the image is small and builds the same way every time |
| `.dockerignore` | What stays out of the image: Git history, tests, notes, MLflow records |
| `fuel_model/data.py` | `data_fingerprint` moved here from `tracking.py`, so the service runs without MLflow |

## Why it matters
"It works on my laptop" is not enough for a service. The container carries its own Linux, its own Python and the exact package versions, so it runs the same on your laptop, a colleague's computer or Google Cloud. Stage 5 sends this same image to the cloud.

1- what is difference between image and container Image vs container: the image is the packed, frozen recipe result: Linux, Python, packages, your code and data, all saved as one file that never changes. A container is a running copy of that image. One image can start many containers, like one recipe making many plates of the same dish. When you ran docker build, you made the image; docker run started a container from it.
2- Why install packages before copying the code? Docker saves each step of the build. If a step's inputs haven't changed, it reuses the saved result instead of redoing it. The packages rarely change, but the code changes often. By installing the packages first, a code change only reruns the quick copy steps at the end. The 325-second package install is reused, so a rebuild takes seconds instead of about 6 minutes.
3- Why pin exact versions? Just writing pandas installs whatever version is newest on the day of the build. A new version could change how a function behaves or break your code, so the same Dockerfile could give a different result, or fail, next month or in the cloud. pandas==3.0.5 makes every build identical to the one you tested.