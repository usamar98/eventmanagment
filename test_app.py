import unittest
from unittest.mock import MagicMock
import json
from main import process_image

class TestProcessImage(unittest.TestCase):
    def test_process_image_success(self):
        # Mock Image
        mock_image = MagicMock()

        # Mock Model and Response
        mock_model = MagicMock()
        mock_response = MagicMock()

        expected_data = {
            "Vendor Name": "Test Store",
            "Date": "2023-10-27",
            "Total Amount": "100.00",
            "Currency": "USD",
            "Invoice ID": "12345",
            "Tax Amount": "5.00"
        }

        mock_response.text = json.dumps(expected_data)
        mock_model.generate_content.return_value = mock_response

        # Call function
        result = process_image(mock_image, mock_model)

        # Assertions
        self.assertEqual(result, expected_data)
        mock_model.generate_content.assert_called_once()
        args, kwargs = mock_model.generate_content.call_args
        self.assertEqual(kwargs['generation_config'], {"response_mime_type": "application/json"})

    def test_process_image_missing_fields(self):
        # Mock Image
        mock_image = MagicMock()

        # Mock Model and Response
        mock_model = MagicMock()
        mock_response = MagicMock()

        # Missing Tax Amount in response
        partial_data = {
            "Vendor Name": "Test Store",
            "Date": "2023-10-27",
            "Total Amount": "100.00",
            "Currency": "USD",
            "Invoice ID": "12345"
        }

        mock_response.text = json.dumps(partial_data)
        mock_model.generate_content.return_value = mock_response

        # Call function
        result = process_image(mock_image, mock_model)

        # Check that missing field is filled with "N/A"
        self.assertEqual(result["Tax Amount"], "N/A")
        self.assertEqual(result["Vendor Name"], "Test Store")

    def test_process_image_invalid_json(self):
        # Mock Image
        mock_image = MagicMock()

        # Mock Model and Response
        mock_model = MagicMock()
        mock_response = MagicMock()

        mock_response.text = "Invalid JSON"
        mock_model.generate_content.return_value = mock_response

        # Expect JSONDecodeError (or whatever exception process_image propagates)
        with self.assertRaises(json.JSONDecodeError):
            process_image(mock_image, mock_model)

if __name__ == '__main__':
    unittest.main()
