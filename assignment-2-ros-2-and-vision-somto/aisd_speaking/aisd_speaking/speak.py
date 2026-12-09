import io
from gtts import gTTS
from pydub import AudioSegment
from pydub.playback import play

from aisd_msgs.srv import Speak
import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool


class SpeakService(Node):

    def __init__(self):
        super().__init__('speak_service')
        # service named 'speak' so it matches create_client(Speak, 'speak') in speak_client.py
        self.srv = self.create_service(Speak, 'speak', self.speak_callback)
        # tells recording_publisher when we are talking so it doesn't record us
        self.speaking_pub = self.create_publisher(Bool, 'speaking', 10)

    def speak_callback(self, request, response):
        # in-memory file so nothing is written to disk
        with io.BytesIO() as f:
            # google text to speech turns the words into mp3 data
            gTTS(text=request.words, lang='en').write_to_fp(f)
            # go back to the start of the buffer so it can be read
            f.seek(0)
            # pydub decodes the mp3 (uses ffmpeg)
            song = AudioSegment.from_file(f, format="mp3")
            # play it on the speakers, mic ignores us while this runs
            self.speaking_pub.publish(Bool(data=True))
            play(song)
            self.speaking_pub.publish(Bool(data=False))
        response.response = "OK"
        return response


def main(args=None):
    rclpy.init(args=args)

    speak_service = SpeakService()

    rclpy.spin(speak_service)

    speak_service.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()