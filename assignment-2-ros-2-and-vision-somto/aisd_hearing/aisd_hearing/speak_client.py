#!/usr/bin/env python

from std_msgs.msg import String
from aisd_msgs.srv import Speak
import rclpy
from rclpy.node import Node

class SpeakClient(Node):
    def __init__(self):
        super().__init__('speak_client')
        self.cli = self.create_client(Speak, 'speak')
        while not self.cli.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('service not available, waiting again...')
        self.req = Speak.Request()
        self.future = None
        self.waiting = None
        self.subscription = self.create_subscription(
            String,
            'words',
            self.listener_callback,
            1)
        self.subscription  # prevent unused variable warning

    def listener_callback(self, msg):
        self.get_logger().info('I heard tgk: "%s"' % msg.data)
        # skip empty text and our own "I heard ..." coming back through the mic
        if msg.data == '' or 'i heard' in msg.data.lower():
            return
        text = 'I heard: "%s"' % msg.data
        if self.future is not None and not self.future.done():
            # still speaking, only remember the newest words
            self.waiting = text
            return
        self.send_request(text)

    def send_request(self, text):
        self.req.words = text
        self.future = self.cli.call_async(self.req)
        # don't block inside a callback, get the answer when it arrives
        self.future.add_done_callback(self.response_callback)

    def response_callback(self, future):
        self.get_logger().info('I got tgk: "%s"' % future.result())
        if self.waiting is not None:
            text = self.waiting
            self.waiting = None
            self.send_request(text)

def main(args=None):

    rclpy.init(args=args)
    speak_client = SpeakClient()
    rclpy.spin(speak_client)
    speak_client.destroy_node()
    rclpy.shutdown()

if __name__ == "__main__":
    main()