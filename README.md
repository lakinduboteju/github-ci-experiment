# GitHub CI Experiment

This repository is a personal learning project for exploring GitHub Actions, workflows, and self-hosted runners.

## Purpose

The experiment will use a self-hosted GitHub Actions runner that runs inside a Docker container on the host machine. A workflow invoked from GitHub will use that runner to synchronize and build the Android Open Source Project (AOSP) for a requested Android version and device type.

The project is intentionally structured as a practical CI experiment: the GitHub Actions workflow should remain minimal and readable, while the heavier synchronization and build logic should live in separate scripts that can be tested and evolved independently.

## Learning goals

This project is intended to provide hands-on experience with:

- Creating and configuring a GitHub Actions workflow.
- Understanding workflow dispatches and user-provided inputs.
- Setting up a Docker-based self-hosted GitHub Actions runner.
- Registering and using a self-hosted runner for a personal repository.
- Running resource-intensive AOSP synchronization and builds from an action.
- Keeping workflow definitions small by delegating operational work to scripts.
- Monitoring workflow status after it has been triggered.
- Following action steps and logs in real time while a job is running.
- Separating runner setup, source synchronization, and build concerns clearly.

## Planned workflow

The primary workflow will be manually invokable through GitHub Actions. It will accept inputs such as:

- The Android version or AOSP branch to synchronize.
- The target device type or build target.

After receiving those inputs, the workflow will run on the Docker-hosted self-hosted runner and will:

1. Prepare or validate the build environment.
2. Synchronize the requested AOSP source tree.
3. Configure the requested device target.
4. Build AOSP.
5. Expose clear status and logs through the GitHub Actions interface.

The exact Android versions, device targets, Docker image, storage layout, caching strategy, and build commands will be introduced incrementally as part of the experiment.

## Repository direction

The repository will eventually contain:

- Minimal workflow definitions under `.github/workflows/`.
- Separate scripts for runner support, AOSP synchronization, and building.
- Documentation for setting up and operating the Docker-based runner.
- Notes about observations, limitations, troubleshooting, and lessons learned.

Because AOSP synchronization and compilation can require substantial disk space, memory, CPU time, and network bandwidth, the workflows and scripts will be designed with the constraints of the host machine in mind.

## Scope

This is an educational and experimental project. It is not intended to provide a production Android build service. The emphasis is on understanding how GitHub CI components work together and on making each part of the process observable, reproducible, and easy to explain.

