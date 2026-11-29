"""
OTHRYS Fleet Sentinel - Live vital checks for services.
"""

import unittest
from unittest.mock import patch, MagicMock
import json
from datetime import datetime


class LiveVitalCheck:
    """Represents a single live vital check."""
    
    def __init__(self, name, url, expected_status=200, check_type='http'):
        self.name = name
        self.url = url
        self.expected_status = expected_status
        self.check_type = check_type
        self.last_check_time = None
        self.last_status = None
        self.last_error = None
    
    def run_check(self):
        """Execute the vital check and return result."""
        self.last_check_time = datetime.utcnow().isoformat() + 'Z'
        
        try:
            if self.check_type == 'http':
                result = self._check_http()
            else:
                result = {'status': 'unknown', 'error': f'Unknown check type: {self.check_type}'}
            
            self.last_status = result.get('status')
            self.last_error = result.get('error')
            return result
        except Exception as e:
            self.last_status = 'error'
            self.last_error = str(e)
            return {'status': 'error', 'error': str(e)}
    
    def _check_http(self):
        """Perform HTTP status check."""
        try:
            import urllib.request
            import urllib.error
            
            request = urllib.request.Request(self.url, method='HEAD')
            request.add_header('User-Agent', 'OTHRYS-Fleet-Sentinel/1.0')
            
            with urllib.request.urlopen(request, timeout=10) as response:
                status_code = response.getcode()
                
                if status_code == self.expected_status:
                    return {'status': 'ok', 'code': status_code}
                else:
                    return {
                        'status': 'fail',
                        'code': status_code,
                        'expected': self.expected_status,
                        'error': f'Expected status {self.expected_status}, got {status_code}'
                    }
        except urllib.error.HTTPError as e:
            return {
                'status': 'fail',
                'code': e.code,
                'expected': self.expected_status,
                'error': f'HTTP Error {e.code}: {e.reason}'
            }
        except urllib.error.URLError as e:
            return {
                'status': 'error',
                'error': f'URL Error: {e.reason}'
            }
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e)
            }


class FleetSentinel:
    """Manages multiple live vital checks for fleet services."""
    
    def __init__(self):
        self.checks = {}
        self.results = {}
    
    def add_check(self, name, url, expected_status=200, check_type='http'):
        """Add a new vital check."""
        self.checks[name] = LiveVitalCheck(name, url, expected_status, check_type)
    
    def run_all_checks(self):
        """Run all registered vital checks."""
        for name, check in self.checks.items():
            self.results[name] = check.run_check()
        return self.results
    
    def get_failures(self):
        """Get list of failed checks."""
        failures = []
        for name, result in self.results.items():
            if result.get('status') != 'ok':
                failures.append({
                    'name': name,
                    'result': result
                })
        return failures
    
    def generate_report(self):
        """Generate a report of all check results."""
        return {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'checks': {name: {
                'status': check.last_status,
                'error': check.last_error
            } for name, check in self.checks.items()},
            'failures': self.get_failures()
        }


def check_favicon_privacy():
    """
    Check the privacy endpoint for favicon service.
    Returns True if privacy page is accessible (HTTP 200), False otherwise.
    """
    privacy_url = 'https://othrys.be/legal/privacy'
    check = LiveVitalCheck('favicon_privacy', privacy_url, expected_status=200)
    result = check.run_check()
    return result.get('status') == 'ok'


def check_favicon_app_icon():
    """
    Check the main favicon service endpoint.
    Returns True if service is accessible (HTTP 200), False otherwise.
    """
    favicon_url = 'https://favicon.othrys.be/'
    check = LiveVitalCheck('favicon_app_icon', favicon_url, expected_status=200)
    result = check.run_check()
    return result.get('status') == 'ok'


def run_fleet_vitals():
    """
    Run all fleet vital checks and return results.
    This is the main entry point for the fleet sentinel.
    """
    sentinel = FleetSentinel()
    
    # Add privacy check for favicon service
    sentinel.add_check('favicon_privacy', 'https://othrys.be/legal/privacy', expected_status=200)
    
    # Add main favicon service check
    sentinel.add_check('favicon_app_icon', 'https://favicon.othrys.be/', expected_status=200)
    
    # Run all checks
    results = sentinel.run_all_checks()
    
    # Generate report
    report = sentinel.generate_report()
    
    return report


class TestFleetSentinel(unittest.TestCase):
    """Tests for FleetSentinel functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.sentinel = FleetSentinel()
    
    @patch('urllib.request.urlopen')
    def test_check_http_success(self, mock_urlopen):
        """Test successful HTTP check."""
        mock_response = MagicMock()
        mock_response.getcode.return_value = 200
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_response
        
        check = LiveVitalCheck('test', 'https://example.com', expected_status=200)
        result = check.run_check()
        
        self.assertEqual(result['status'], 'ok')
        self.assertEqual(result['code'], 200)
    
    @patch('urllib.request.urlopen')
    def test_check_http_failure(self, mock_urlopen):
        """Test HTTP check with unexpected status code."""
        import urllib.error
        
        mock_urlopen.side_effect = urllib.error.HTTPError(
            'https://example.com', 402, 'Payment Required', {}, None
        )
        
        check = LiveVitalCheck('test', 'https://example.com', expected_status=200)
        result = check.run_check()
        
        self.assertEqual(result['status'], 'fail')
        self.assertEqual(result['code'], 402)
    
    @patch('urllib.request.urlopen')
    def test_check_http_error(self, mock_urlopen):
        """Test HTTP check with connection error."""
        import urllib.error
        
        mock_urlopen.side_effect = urllib.error.URLError('Connection refused')
        
        check = LiveVitalCheck('test', 'https://example.com', expected_status=200)
        result = check.run_check()
        
        self.assertEqual(result['status'], 'error')
    
    def test_add_check(self):
        """Test adding a check to sentinel."""
        self.sentinel.add_check('test_check', 'https://example.com')
        self.assertIn('test_check', self.sentinel.checks)
    
    @patch('urllib.request.urlopen')
    def test_run_all_checks(self, mock_urlopen):
        """Test running all checks."""
        mock_response = MagicMock()
        mock_response.getcode.return_value = 200
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_response
        
        self.sentinel.add_check('check1', 'https://example1.com')
        self.sentinel.add_check('check2', 'https://example2.com')
        
        results = self.sentinel.run_all_checks()
        
        self.assertIn('check1', results)
        self.assertIn('check2', results)
        self.assertEqual(results['check1']['status'], 'ok')
        self.assertEqual(results['check2']['status'], 'ok')
    
    def test_get_failures(self):
        """Test getting failures from results."""
        self.sentinel.add_check('check1', 'https://example1.com')
        self.sentinel.add_check('check2', 'https://example2.com')
        
        # Manually set results to simulate failures
        self.sentinel.results = {
            'check1': {'status': 'ok'},
            'check2': {'status': 'fail', 'error': 'HTTP 402'}
        }
        
        failures = self.sentinel.get_failures()
        
        self.assertEqual(len(failures), 1)
        self.assertEqual(failures[0]['name'], 'check2')
    
    def test_generate_report(self):
        """Test report generation."""
        self.sentinel.add_check('check1', 'https://example1.com')
        
        with patch.object(self.sentinel.checks['check1'], 'run_check') as mock_run:
            mock_run.return_value = {'status': 'ok', 'code': 200}
            self.sentinel.run_all_checks()
        
        report = self.sentinel.generate_report()
        
        self.assertIn('timestamp', report)
        self.assertIn('checks', report)
        self.assertIn('failures', report)
    
    @patch('urllib.request.urlopen')
    def test_check_favicon_privacy_success(self, mock_urlopen):
        """Test favicon privacy check success."""
        mock_response = MagicMock()
        mock_response.getcode.return_value = 200
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_response
        
        result = check_favicon_privacy()
        self.assertTrue(result)
    
    @patch('urllib.request.urlopen')
    def test_check_favicon_privacy_failure(self, mock_urlopen):
        """Test favicon privacy check failure (HTTP 402)."""
        import urllib.error
        
        mock_urlopen.side_effect = urllib.error.HTTPError(
            'https://othrys.be/legal/privacy', 402, 'Payment Required', {}, None
        )
        
        result = check_favicon_privacy()
        self.assertFalse(result)
    
    @patch('urllib.request.urlopen')
    def test_check_favicon_app_icon_success(self, mock_urlopen):
        """Test favicon app icon check success."""
        mock_response = MagicMock()
        mock_response.getcode.return_value = 200
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_response
        
        result = check_favicon_app_icon()
        self.assertTrue(result)
    
    @patch('urllib.request.urlopen')
    def test_run_fleet_vitals(self, mock_urlopen):
        """Test running all fleet vitals."""
        mock_response = MagicMock()
        mock_response.getcode.return_value = 200
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_response
        
        report = run_fleet_vitals()
        
        self.assertIn('timestamp', report)
        self.assertIn('checks', report)
        self.assertIn('favicon_privacy', report['checks'])
        self.assertIn('favicon_app_icon', report['checks'])


if __name__ == '__main__':
    unittest.main()
