import os
import time
from dotenv import load_dotenv
from src.state_consumer import StateConsumer

# Load .env values
load_dotenv()

def handle_state(state: dict):
    """
    This function is executed every time a new state
    is received from Nuvla/SkyStore.
    """

    print("\n======= NEW STATE RECEIVED =======")

    # Basic inspection
    print("State keys:", list(state.keys()))

    # Metadata injected by StateConsumer
    print(f"Download URL: {state.get('_download_url')}")
    print(f"S3 Bucket:     {state.get('_s3_bucket')}")
    print(f"S3 Object Key: {state.get('_s3_object')}")
    print(f"S3 Tags:       {state.get('_s3_tags')}")

    print("===================================\n")


def main():
    # Create the consumer using .env variables
    consumer = StateConsumer(
        # Nuvla
        nuvla_endpoint=os.getenv("NUVLA_ENDPOINT"),
        nuvla_key=os.getenv("NUVLA_KEY"),
        nuvla_secret=os.getenv("NUVLA_SECRET"),

        # MQTT
        mqtt_broker=os.getenv("NUVLA_MQTT_BROKER"),
        mqtt_port=int(os.getenv("NUVLA_MQTT_PORT")),
        mqtt_topic=os.getenv("NUVLA_MQTT_TOPIC"),

        # S3 / SkyStore
        s3_endpoint=os.getenv("S3_ENDPOINT"),
        s3_bucket=os.getenv("S3_BUCKET"),
        s3_access_key=os.getenv("S3_ACCESS_KEY"),
        s3_secret_key=os.getenv("S3_SECRET_KEY"),
    )

    print("Connecting to Nuvla…")
    if not consumer.connect_nuvla():
        print("❌ Failed to connect to Nuvla")
        return

    print("Connecting to SkyStore…")
    if not consumer.connect_s3():
        print("❌ Failed to connect to S3")
        return

    print("Starting state consumer…")
    consumer.start(handle_state)

    # Keep service alive
    while True:
        time.sleep(1)


if __name__ == "__main__":
    main()
