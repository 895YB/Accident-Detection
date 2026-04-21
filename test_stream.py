import streamlink

def test_stream():
    url = "https://www.youtube.com/watch?v=6dp-bvQ7RWo"
    print(f"Testing stream connection to {url}")
    try:
        streams = streamlink.streams(url)
        if not streams:
            print("No streams found.")
            return
        print("Available streams:", streams.keys())
        best_stream = streams.get("best")
        if best_stream:
            print("Successfully resolved stream URL:")
            print(best_stream.url)
    except Exception as e:
        print(f"Error accessing stream: {e}")

if __name__ == "__main__":
    test_stream()
