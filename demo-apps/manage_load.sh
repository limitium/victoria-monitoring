#!/bin/bash

COMMAND=$1

if [ "$COMMAND" == "start" ]; then
    echo "Starting load generator..."
    docker-compose start load-generator
elif [ "$COMMAND" == "stop" ]; then
    echo "Stopping load generator..."
    docker-compose stop load-generator
else
    echo "Usage: ./manage_load.sh [start|stop]"
fi
