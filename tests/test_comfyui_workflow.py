import unittest

from core.comfyui_client import ComfyUIClient


class ComfyUIWorkflowTests(unittest.TestCase):
    def test_workflow_contains_required_nodes_and_prompt(self):
        workflow = ComfyUIClient.build_workflow(
            "red sports car", "blurry", "test-checkpoint.safetensors", 768, 512, 20
        )
        self.assertEqual(workflow["6"]["inputs"]["text"], "red sports car")
        self.assertEqual(workflow["7"]["inputs"]["text"], "blurry")
        self.assertEqual(workflow["4"]["inputs"]["ckpt_name"], "test-checkpoint.safetensors")
        self.assertEqual(workflow["5"]["inputs"]["width"], 768)
        self.assertEqual(workflow["5"]["inputs"]["height"], 512)
        self.assertEqual(workflow["3"]["inputs"]["steps"], 20)
        self.assertEqual(workflow["9"]["class_type"], "SaveImage")


if __name__ == "__main__":
    unittest.main()
