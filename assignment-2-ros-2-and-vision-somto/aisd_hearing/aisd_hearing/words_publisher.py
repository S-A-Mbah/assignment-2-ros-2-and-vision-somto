#!/usr/bin/env python

from std_msgs.msg import String
from aisd_msgs.srv import Speak
import rclpy
from rclpy.node import Node

import wave
import struct

import sys
import glob
import os

import whisper
import numpy as np

class WordsPublisher(Node):
    def __init__(self):
        super().__init__('words_publisher')
        self.publisher_ = self.create_publisher(String, 'words', 10)
        self.subscription = self.create_subscription(
            String,
            'recording',
            self.listener_callback,
            1)  # keep only the newest recording, drop old ones while whisper is busy
        self.subscription  # prevent unused variable warning

        self.model = whisper.load_model("base")

    def listener_callback(self, msg):
        self.get_logger().info('whisper is analysing: "%s"' % msg.data)
        # read the wav ourselves instead of whisper starting ffmpeg every time
        audio_file = wave.open(msg.data)
        audio = np.frombuffer(audio_file.readframes(-1), np.int16).astype(np.float32) / 32768.0
        audio_file.close()

        text = String()
        text.data = self.mystt(None, audio)
        if text.data == '':
            return
        self.get_logger().info('I heard: "%s"' % text.data)
        self.publisher_.publish(text)

    def mystt(self,fs, audio):
        transcription = self.model.transcribe(audio,fp16=False, language='English', condition_on_previous_text=False)
        self.get_logger().info('transcribe_result is: "%s"' % transcription['text'])
        return transcription['text'].strip()

def main(args=None):
    rclpy.init(args=args)

    words_publisher = WordsPublisher()

    rclpy.spin(words_publisher)

    words_publisher.destroy_node()
    rclpy.shutdown()

if __name__ == "__main__":
    main()