import unittest
from core.parser import parse_cpu, parse_memory, parse_storage, parse_gpu

class ParserTests(unittest.TestCase):
    def test_cpu(self):
        result = parse_cpu("Model name: Example CPU\nCPU(s): 8\nArchitecture: x86_64\n")
        self.assertEqual(result["model_name"], "Example CPU")
        self.assertEqual(result["threads"], "8")

    def test_memory(self):
        result = parse_memory("              total        used        free      shared  buff/cache   available\nMem:     16000000000 6000000000 1000000000 100000000 9000000000 9000000000\n")
        self.assertEqual(result["total_bytes"], 16000000000)
        self.assertEqual(result["available_bytes"], 9000000000)

    def test_storage(self):
        result = parse_storage('{"blockdevices":[{"name":"nvme0n1","size":"512G","type":"disk","tran":"nvme","rota":0}]}')
        self.assertEqual(result["devices"][0]["type_estimate"], "NVMe")

    def test_gpu(self):
        result = parse_gpu("01:00.0 VGA compatible controller: Example Graphics [1234:5678]")
        self.assertIn("Example Graphics", result["summary"])

if __name__ == "__main__":
    unittest.main()
