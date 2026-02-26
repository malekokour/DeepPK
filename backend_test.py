#!/usr/bin/env python3
"""
DeepPK Backend API Testing Suite
Tests authentication, project management, data loading, and model fitting APIs
"""

import requests
import sys
import json
import time
from datetime import datetime

class DeepPKAPITester:
    def __init__(self, base_url="https://deeppk-v2.preview.emergentagent.com"):
        self.base_url = base_url
        self.token = None
        self.tests_run = 0
        self.tests_passed = 0
        self.created_projects = []
        self.test_user_email = f"test_user_{int(time.time())}@example.com"
        
    def log(self, message):
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {message}")
        
    def run_test(self, name, method, endpoint, expected_status, data=None, files=None):
        """Run a single API test"""
        url = f"{self.base_url}/api/{endpoint}" if not endpoint.startswith('http') else endpoint
        headers = {'Content-Type': 'application/json'} if not files else {}
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'
            
        self.tests_run += 1
        self.log(f"🔍 Testing {name}... ({method} {endpoint})")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers)
            elif method == 'POST':
                if files:
                    # Remove Content-Type for multipart
                    headers.pop('Content-Type', None)
                    response = requests.post(url, files=files, headers=headers)
                else:
                    response = requests.post(url, json=data, headers=headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)
            else:
                raise ValueError(f"Unsupported method: {method}")
                
            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                self.log(f"✅ {name} - Status: {response.status_code}")
                try:
                    return True, response.json()
                except:
                    return True, response.text
            else:
                self.log(f"❌ {name} - Expected {expected_status}, got {response.status_code}")
                self.log(f"   Response: {response.text[:200]}")
                return False, {}
                
        except Exception as e:
            self.log(f"❌ {name} - Error: {str(e)}")
            return False, {}
    
    def test_system_info(self):
        """Test system info endpoint"""
        success, response = self.run_test(
            "System Info", "GET", "", 200
        )
        if success:
            self.log(f"   PyTorch available: {response.get('torch_available', 'Unknown')}")
        return success
    
    def test_sample_datasets(self):
        """Test sample datasets endpoint"""
        success, response = self.run_test(
            "Sample Datasets", "GET", "sample-datasets", 200
        )
        if success and isinstance(response, list):
            self.log(f"   Found {len(response)} sample datasets")
            for ds in response:
                self.log(f"   - {ds.get('name', 'Unknown')}: {ds.get('n_points', 0)} points")
        return success, response if success else []
    
    def test_register(self):
        """Test user registration"""
        success, response = self.run_test(
            "User Registration", "POST", "auth/register", 200,
            data={
                "name": "Test User",
                "email": self.test_user_email,
                "password": "TestPass123!"
            }
        )
        if success and 'token' in response:
            self.token = response['token']
            self.log(f"   Registered user: {response.get('user', {}).get('name')}")
            return True
        return False
    
    def test_login(self):
        """Test user login"""
        success, response = self.run_test(
            "User Login", "POST", "auth/login", 200,
            data={
                "email": self.test_user_email,
                "password": "TestPass123!"
            }
        )
        if success and 'token' in response:
            self.token = response['token']
            self.log(f"   Logged in user: {response.get('user', {}).get('name')}")
            return True
        return False
    
    def test_auth_me(self):
        """Test auth/me endpoint"""
        success, response = self.run_test(
            "Auth Me", "GET", "auth/me", 200
        )
        if success:
            self.log(f"   User: {response.get('name')} ({response.get('email')})")
        return success
    
    def test_create_project(self, name="Test PK Project", description="Test project for API testing"):
        """Test project creation"""
        success, response = self.run_test(
            "Create Project", "POST", "projects", 200,
            data={"name": name, "description": description}
        )
        if success and 'id' in response:
            project_id = response['id']
            self.created_projects.append(project_id)
            self.log(f"   Created project: {response.get('name')} (ID: {project_id})")
            return project_id
        return None
    
    def test_list_projects(self):
        """Test listing projects"""
        success, response = self.run_test(
            "List Projects", "GET", "projects", 200
        )
        if success and isinstance(response, list):
            self.log(f"   Found {len(response)} projects")
            return response
        return []
    
    def test_get_project(self, project_id):
        """Test getting project details"""
        success, response = self.run_test(
            "Get Project", "GET", f"projects/{project_id}", 200
        )
        if success:
            self.log(f"   Project: {response.get('name')} - Status: {response.get('status')}")
        return success, response if success else {}
    
    def test_load_sample_data(self, project_id, dataset_name="theophylline"):
        """Test loading sample data into project"""
        success, response = self.run_test(
            "Load Sample Data", "POST", f"projects/{project_id}/sample-data", 200,
            data={"dataset_name": dataset_name}
        )
        if success:
            self.log(f"   Loaded dataset: {response.get('dataset')} - {response.get('n_points')} points")
        return success
    
    def test_model_fitting(self, project_id):
        """Test starting model fitting"""
        success, response = self.run_test(
            "Start Model Fitting", "POST", f"projects/{project_id}/fit", 200,
            data={
                "dose": 320.0,
                "route": "oral", 
                "models": ["1-compartment", "2-compartment", "neural_ode"],
                "neural_ode_epochs": 100,  # Reduced for testing
                "neural_ode_lr": 0.01,
                "neural_ode_hidden": 32
            }
        )
        if success:
            self.log(f"   Fitting started for models: {response.get('models', [])}")
        return success
    
    def test_poll_fitting_completion(self, project_id, max_wait=120):
        """Poll project status until fitting completes"""
        self.log(f"📊 Polling project {project_id} for completion (max {max_wait}s)...")
        start_time = time.time()
        
        while time.time() - start_time < max_wait:
            success, project = self.test_get_project(project_id)
            if not success:
                return False, None
                
            status = project.get('status')
            if status == 'completed':
                self.log("✅ Model fitting completed successfully!")
                return True, project
            elif status == 'failed':
                error = project.get('error', 'Unknown error')
                self.log(f"❌ Model fitting failed: {error}")
                return False, project
            elif status == 'fitting':
                self.log(f"⏳ Still fitting... ({int(time.time() - start_time)}s elapsed)")
                time.sleep(5)
            else:
                time.sleep(2)
        
        self.log(f"⏰ Timeout after {max_wait}s")
        return False, None
    
    def test_delete_project(self, project_id):
        """Test project deletion"""
        success, response = self.run_test(
            "Delete Project", "DELETE", f"projects/{project_id}", 200
        )
        if success:
            self.log(f"   Deleted project {project_id}")
        return success
    
    def validate_results(self, project):
        """Validate model fitting results structure"""
        results = project.get('results')
        if not results:
            self.log("❌ No results found in project")
            return False
            
        self.log("🔬 Validating results structure...")
        
        # Check required fields
        required_fields = ['models', 'dose', 'route']
        for field in required_fields:
            if field not in results:
                self.log(f"❌ Missing required field: {field}")
                return False
        
        models = results.get('models', [])
        successful_models = [m for m in models if m.get('success')]
        failed_models = [m for m in models if not m.get('success')]
        
        self.log(f"   Successful models: {len(successful_models)}")
        self.log(f"   Failed models: {len(failed_models)}")
        
        # Check each successful model has required metrics
        for model in successful_models:
            metrics = model.get('metrics', {})
            required_metrics = ['aic', 'bic', 'rmse', 'r_squared', 'mae']
            for metric in required_metrics:
                if metric not in metrics:
                    self.log(f"❌ Model {model.get('model_name')} missing metric: {metric}")
                    return False
            
            # Check predictions exist
            if 'predictions' not in model or 'prediction_times' not in model:
                self.log(f"❌ Model {model.get('model_name')} missing predictions")
                return False
                
            self.log(f"   ✅ {model.get('model_name')}: AIC={metrics.get('aic'):.2f}, RMSE={metrics.get('rmse'):.4f}, R²={metrics.get('r_squared'):.3f}")
        
        # Check best model selection
        if 'best_model' in results and successful_models:
            self.log(f"   🏆 Best model: {results['best_model']}")
        
        return len(successful_models) > 0

def main():
    """Main test runner"""
    tester = DeepPKAPITester()
    
    print("🧪 DeepPK Backend API Test Suite")
    print("=" * 50)
    
    # Test system endpoints
    if not tester.test_system_info():
        print("❌ System info failed - API may be down")
        return 1
    
    # Test sample datasets
    success, datasets = tester.test_sample_datasets()
    if not success or len(datasets) == 0:
        print("❌ Sample datasets failed")
        return 1
    
    # Test authentication flow
    if not tester.test_register():
        print("❌ User registration failed")
        return 1
    
    if not tester.test_auth_me():
        print("❌ Auth/me endpoint failed")
        return 1
    
    # Test login (with new token)
    if not tester.test_login():
        print("❌ User login failed")
        return 1
    
    # Test project management
    project_id = tester.test_create_project()
    if not project_id:
        print("❌ Project creation failed")
        return 1
    
    projects = tester.test_list_projects()
    if len(projects) == 0:
        print("❌ Project listing failed")
        return 1
    
    # Test data loading
    if not tester.test_load_sample_data(project_id):
        print("❌ Sample data loading failed")
        return 1
    
    # Test model fitting
    if not tester.test_model_fitting(project_id):
        print("❌ Model fitting start failed")
        return 1
    
    # Wait for completion and validate results
    success, final_project = tester.test_poll_fitting_completion(project_id)
    if success and final_project:
        if not tester.validate_results(final_project):
            print("❌ Results validation failed")
            return 1
    else:
        print("❌ Model fitting did not complete successfully")
        return 1
    
    # Clean up
    tester.test_delete_project(project_id)
    
    # Final results
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {tester.tests_passed}/{tester.tests_run} passed ({tester.tests_passed/tester.tests_run*100:.1f}%)")
    
    if tester.tests_passed == tester.tests_run:
        print("✅ All backend tests passed!")
        return 0
    else:
        print("❌ Some tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())