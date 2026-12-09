#!/usr/bin/env python

import json
import urllib.request

from std_msgs.msg import String
from aisd_msgs.srv import Speak
import rclpy
from rclpy.node import Node

OLLAMA_URL = 'http://localhost:11434/api/generate'


class OllamaClient(Node):
    def __init__(self):
        super().__init__('ollama_client')
        # model can be changed with: --ros-args -p model:=<name>
        self.declare_parameter('model', 'qwen2.5:0.5b')
        self.model = self.get_parameter('model').value

        self.cli = self.create_client(Speak, 'speak')
        while not self.cli.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('service not available, waiting again...')
        self.req = Speak.Request()

        self.publisher_ = self.create_publisher(String, 'answer', 10)
        # queue of 1: words that come in while ollama is thinking replace each other,
        # so we only answer the newest question
        self.subscription = self.create_subscription(
            String,
            'words',
            self.listener_callback,
            1)
        self.subscription  # prevent unused variable warning

    def listener_callback(self, msg):
        if msg.data == '' or 'i heard' in msg.data.lower():
            return
        self.get_logger().info('asking %s: "%s"' % (self.model, msg.data))
        try:
            answer = self.ask_ollama(msg.data)
        except Exception as e:
            self.get_logger().error('ollama failed: %s' % e)
            return
        if answer == '':
            return
        self.get_logger().info('ollama says: "%s"' % answer)

        text = String()
        text.data = answer
        self.publisher_.publish(text)

        self.req.words = answer
        self.future = self.cli.call_async(self.req)

    def ask_ollama(self, question):
        data = {
            'model': self.model,
            'prompt': question,
            'system': 'You are a helpful robot. Answer in one short sentence.',
            'stream': False,
            'keep_alive': '30m',  # keep the model loaded so later answers are quicker
            'options': {'num_predict': 60},  # short answers are faster to make and to speak
        }
        req = urllib.request.Request(OLLAMA_URL,
                                     data=json.dumps(data).encode('utf-8'),
                                     headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read())['response'].strip()


def main(args=None):
    rclpy.init(args=args)

    ollama_client = OllamaClient()

    rclpy.spin(ollama_client)

    ollama_client.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()