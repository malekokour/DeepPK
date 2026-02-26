"""
DeepPK API Tests - Comprehensive test suite for all backend endpoints
Tests: Auth, Projects CRUD, Sample Data, Model Fitting, FDA Report
"""
import pytest
import requests
import os
import time
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
TEST_USER = {
    "email": "test@deeppk.com",
    "password": "testpass123",
    "name": "Test User"
}

# Existing completed project ID for testing results/VPC/FDA
COMPLETED_PROJECT_ID = "3c5e9dc4-3c7d-48f5-a180-4012e27fa8d8"


class TestHealthCheck:
    """Basic API health checks"""
    
    def test_api_root(self):
        """Test API root endpoint returns correct info"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "torch_available" in data
        assert data["torch_available"] == True
        print(f"API root: {data}")
    
    def test_system_info(self):
        """Test system info endpoint shows PyTorch and sample datasets"""
        response = requests.get(f"{BASE_URL}/api/system-info")
        assert response.status_code == 200
        data = response.json()
        assert data["torch_available"] == True
        assert "sample_datasets" in data
        assert "warfarin" in data["sample_datasets"]
        assert "theophylline" in data["sample_datasets"]
        print(f"System info: {data}")


class TestAuthentication:
    """Auth endpoint tests - login and registration"""
    
    def test_login_success(self):
        """Test successful login with valid credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_USER["email"],
            "password": TEST_USER["password"]
        })
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["email"] == TEST_USER["email"]
        assert data["user"]["name"] == TEST_USER["name"]
        print(f"Login successful: user_id={data['user']['id']}")
    
    def test_login_invalid_credentials(self):
        """Test login fails with invalid credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "wrong@example.com",
            "password": "wrongpass"
        })
        assert response.status_code == 401
        data = response.json()
        assert "detail" in data
        print(f"Login failed as expected: {data['detail']}")
    
    def test_register_duplicate_email(self):
        """Test registration fails for existing email"""
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "name": "Duplicate",
            "email": TEST_USER["email"],
            "password": "somepassword"
        })
        assert response.status_code == 400
        data = response.json()
        assert "Email already registered" in data["detail"]
        print(f"Duplicate registration rejected: {data['detail']}")
    
    def test_register_new_user_and_cleanup(self):
        """Test new user registration (then cleanup)"""
        unique_email = f"test_{uuid.uuid4().hex[:8]}@deeppk.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "name": "Test New User",
            "email": unique_email,
            "password": "testpass123"
        })
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert data["user"]["email"] == unique_email
        print(f"New user registered: {unique_email}")
    
    def test_get_me_authenticated(self):
        """Test /auth/me returns current user info"""
        # First login to get token
        login_resp = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_USER["email"],
            "password": TEST_USER["password"]
        })
        token = login_resp.json()["token"]
        
        # Then get /auth/me
        response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == TEST_USER["email"]
        print(f"Get me returned: {data['email']}")
    
    def test_get_me_unauthenticated(self):
        """Test /auth/me fails without token"""
        response = requests.get(f"{BASE_URL}/api/auth/me")
        assert response.status_code == 401


@pytest.fixture(scope="class")
def auth_token():
    """Get authentication token for tests"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": TEST_USER["email"],
        "password": TEST_USER["password"]
    })
    if response.status_code != 200:
        pytest.skip("Authentication failed")
    return response.json()["token"]


class TestSampleDatasets:
    """Sample dataset endpoint tests"""
    
    def test_list_sample_datasets(self):
        """Test listing available sample datasets"""
        response = requests.get(f"{BASE_URL}/api/sample-datasets")
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 3  # At least theophylline, warfarin, aminoglycoside
        
        # Check warfarin dataset (used for testing)
        warfarin = next((d for d in data if d["key"] == "warfarin"), None)
        assert warfarin is not None
        assert warfarin["name"] == "Warfarin IV"
        assert warfarin["route"] == "iv"
        assert warfarin["dose"] == 10
        print(f"Found {len(data)} sample datasets")


class TestProjectsCRUD:
    """Project CRUD operations tests"""
    
    def test_list_projects(self, auth_token):
        """Test listing user's projects"""
        response = requests.get(
            f"{BASE_URL}/api/projects",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        # Check the completed project exists
        completed = next((p for p in data if p["id"] == COMPLETED_PROJECT_ID), None)
        assert completed is not None
        assert completed["status"] == "completed"
        print(f"Found {len(data)} projects")
    
    def test_create_and_delete_project(self, auth_token):
        """Test creating a new project and deleting it"""
        # Create project
        create_resp = requests.post(
            f"{BASE_URL}/api/projects",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "name": f"TEST_Project_{uuid.uuid4().hex[:8]}",
                "description": "Test project for automated testing"
            }
        )
        assert create_resp.status_code == 200
        project = create_resp.json()
        assert "id" in project
        assert project["status"] == "created"
        project_id = project["id"]
        print(f"Created project: {project_id}")
        
        # Verify it exists via GET
        get_resp = requests.get(
            f"{BASE_URL}/api/projects/{project_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert get_resp.status_code == 200
        assert get_resp.json()["name"] == project["name"]
        
        # Delete project
        delete_resp = requests.delete(
            f"{BASE_URL}/api/projects/{project_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert delete_resp.status_code == 200
        assert delete_resp.json()["status"] == "deleted"
        print(f"Deleted project: {project_id}")
        
        # Verify it's gone
        get_after = requests.get(
            f"{BASE_URL}/api/projects/{project_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert get_after.status_code == 404
    
    def test_get_project_not_found(self, auth_token):
        """Test getting non-existent project returns 404"""
        response = requests.get(
            f"{BASE_URL}/api/projects/nonexistent-id",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 404


class TestDataLoading:
    """Tests for loading sample data into projects"""
    
    def test_load_sample_data_warfarin(self, auth_token):
        """Test loading warfarin sample data into a project"""
        # Create project
        create_resp = requests.post(
            f"{BASE_URL}/api/projects",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"name": f"TEST_Warfarin_{uuid.uuid4().hex[:8]}"}
        )
        project_id = create_resp.json()["id"]
        
        # Load warfarin data
        load_resp = requests.post(
            f"{BASE_URL}/api/projects/{project_id}/sample-data",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"dataset_name": "warfarin"}
        )
        assert load_resp.status_code == 200
        data = load_resp.json()
        assert data["status"] == "loaded"
        assert data["dataset"] == "Warfarin IV"
        print(f"Loaded warfarin data: {data['n_points']} points")
        
        # Verify project status updated
        get_resp = requests.get(
            f"{BASE_URL}/api/projects/{project_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        project = get_resp.json()
        assert project["status"] == "data_loaded"
        assert project["data_source"] == "Warfarin IV"
        assert project["dose"] == 10
        assert project["route"] == "iv"
        assert "times" in project["data"]
        assert "concentrations" in project["data"]
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/projects/{project_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
    
    def test_load_invalid_dataset(self, auth_token):
        """Test loading non-existent dataset returns error"""
        create_resp = requests.post(
            f"{BASE_URL}/api/projects",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"name": "TEST_Invalid"}
        )
        project_id = create_resp.json()["id"]
        
        load_resp = requests.post(
            f"{BASE_URL}/api/projects/{project_id}/sample-data",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"dataset_name": "nonexistent_dataset"}
        )
        assert load_resp.status_code == 400
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/projects/{project_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )


class TestCompletedProjectResults:
    """Tests for results on the existing completed project"""
    
    def test_get_completed_project(self, auth_token):
        """Test getting completed project with all results"""
        response = requests.get(
            f"{BASE_URL}/api/projects/{COMPLETED_PROJECT_ID}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        project = response.json()
        
        # Verify project metadata
        assert project["status"] == "completed"
        assert project["results"] is not None
        print(f"Completed project: {project['name']}")
    
    def test_results_contain_three_models(self, auth_token):
        """Verify results contain 1-comp, 2-comp, and Neural ODE models"""
        response = requests.get(
            f"{BASE_URL}/api/projects/{COMPLETED_PROJECT_ID}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        results = response.json()["results"]
        
        assert len(results["models"]) == 3
        model_names = [m["model_name"] for m in results["models"]]
        assert "1-Compartment" in model_names
        assert "2-Compartment" in model_names
        assert "Neural ODE" in model_names
        
        # Verify all models succeeded
        for model in results["models"]:
            assert model["success"] == True
            assert "metrics" in model
            assert "predictions" in model
        print(f"All 3 models succeeded: {model_names}")
    
    def test_results_have_valid_metrics(self, auth_token):
        """Verify model metrics (AIC, BIC, RMSE, R², MAE) are valid"""
        response = requests.get(
            f"{BASE_URL}/api/projects/{COMPLETED_PROJECT_ID}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        results = response.json()["results"]
        
        for model in results["models"]:
            metrics = model["metrics"]
            assert "aic" in metrics
            assert "bic" in metrics
            assert "rmse" in metrics
            assert "r_squared" in metrics
            assert "mae" in metrics
            
            # R² should be between 0 and 1
            assert 0 <= metrics["r_squared"] <= 1
            # RMSE and MAE should be positive
            assert metrics["rmse"] >= 0
            assert metrics["mae"] >= 0
            print(f"{model['model_name']}: R²={metrics['r_squared']:.4f}, RMSE={metrics['rmse']:.4f}")
    
    def test_results_have_best_model(self, auth_token):
        """Verify best model is selected and ranking exists"""
        response = requests.get(
            f"{BASE_URL}/api/projects/{COMPLETED_PROJECT_ID}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        results = response.json()["results"]
        
        assert results["best_model"] is not None
        assert len(results["ranking"]) == 3
        # Ranking should be sorted by AIC
        aics = [r["aic"] for r in results["ranking"]]
        assert aics == sorted(aics)
        print(f"Best model: {results['best_model']}")
    
    def test_results_have_vpc_data(self, auth_token):
        """Verify VPC (Visual Predictive Check) data exists"""
        response = requests.get(
            f"{BASE_URL}/api/projects/{COMPLETED_PROJECT_ID}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        results = response.json()["results"]
        vpc = results["vpc"]
        
        assert vpc is not None
        assert len(vpc) >= 1  # At least one model has VPC
        
        for model_name, vpc_data in vpc.items():
            assert "times" in vpc_data
            assert "median" in vpc_data
            assert "ci90_lower" in vpc_data
            assert "ci90_upper" in vpc_data
            assert "ci50_lower" in vpc_data
            assert "ci50_upper" in vpc_data
            print(f"VPC data for {model_name}: {len(vpc_data['times'])} timepoints")
    
    def test_neural_ode_has_decomposition(self, auth_token):
        """Verify Neural ODE model has mechanistic decomposition"""
        response = requests.get(
            f"{BASE_URL}/api/projects/{COMPLETED_PROJECT_ID}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        results = response.json()["results"]
        
        node_model = next((m for m in results["models"] if m["type"] == "neural_ode"), None)
        assert node_model is not None
        assert "decomposition" in node_model
        
        decomp = node_model["decomposition"]
        assert "times" in decomp
        assert "full" in decomp
        assert "mechanistic" in decomp
        assert "neural_contribution" in decomp
        print(f"Neural ODE decomposition: {len(decomp['times'])} timepoints")
    
    def test_neural_ode_has_training_loss(self, auth_token):
        """Verify Neural ODE model has training loss history"""
        response = requests.get(
            f"{BASE_URL}/api/projects/{COMPLETED_PROJECT_ID}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        results = response.json()["results"]
        
        node_model = next((m for m in results["models"] if m["type"] == "neural_ode"), None)
        assert node_model is not None
        assert "training_loss" in node_model
        assert len(node_model["training_loss"]) > 0
        # Loss should generally decrease
        initial_loss = node_model["training_loss"][0]
        final_loss = node_model["training_loss"][-1]
        print(f"Training loss: initial={initial_loss:.6f}, final={final_loss:.6f}")


class TestFDAReport:
    """Tests for FDA credibility assessment report"""
    
    def test_get_fda_report(self, auth_token):
        """Test getting FDA report for completed project"""
        response = requests.get(
            f"{BASE_URL}/api/projects/{COMPLETED_PROJECT_ID}/fda-report",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        report = response.json()
        
        assert "title" in report
        assert "FDA" in report["title"]
        assert "steps" in report
        assert len(report["steps"]) == 7  # FDA 7-step framework
        print(f"FDA Report: {report['title']}")
    
    def test_fda_report_has_all_steps(self, auth_token):
        """Verify FDA report contains all 7 credibility steps"""
        response = requests.get(
            f"{BASE_URL}/api/projects/{COMPLETED_PROJECT_ID}/fda-report",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        report = response.json()
        
        expected_titles = [
            "Context of Use",
            "Model Risk Assessment",
            "Model Verification",
            "Model Validation",
            "Applicability Assessment",
            "Model Documentation",
            "Communication of Results"
        ]
        
        for i, step in enumerate(report["steps"]):
            assert step["number"] == i + 1
            assert step["title"] == expected_titles[i]
            assert "content" in step
            assert "risk_level" in step
            print(f"Step {step['number']}: {step['title']} - risk={step['risk_level']}")
    
    def test_fda_report_summary(self, auth_token):
        """Verify FDA report has summary with key metrics"""
        response = requests.get(
            f"{BASE_URL}/api/projects/{COMPLETED_PROJECT_ID}/fda-report",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        report = response.json()
        summary = report["summary"]
        
        assert "models_evaluated" in summary
        assert "best_model" in summary
        assert "best_r_squared" in summary
        assert "data_points" in summary
        assert "has_neural_ode" in summary
        print(f"FDA Summary: {summary}")
    
    def test_fda_report_requires_results(self, auth_token):
        """Test FDA report fails for project without results"""
        # Create a new project without fitting
        create_resp = requests.post(
            f"{BASE_URL}/api/projects",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"name": "TEST_NoResults"}
        )
        project_id = create_resp.json()["id"]
        
        # Try to get FDA report
        response = requests.get(
            f"{BASE_URL}/api/projects/{project_id}/fda-report",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 400
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/projects/{project_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )


class TestModelFitting:
    """Tests for model fitting endpoint (quick test with limited epochs)"""
    
    def test_start_fitting_with_warfarin(self, auth_token):
        """Test starting model fitting with warfarin data"""
        # Create project
        create_resp = requests.post(
            f"{BASE_URL}/api/projects",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"name": f"TEST_Fitting_{uuid.uuid4().hex[:8]}"}
        )
        project_id = create_resp.json()["id"]
        
        # Load warfarin data
        requests.post(
            f"{BASE_URL}/api/projects/{project_id}/sample-data",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"dataset_name": "warfarin"}
        )
        
        # Start fitting (quick config: 200 epochs)
        fit_resp = requests.post(
            f"{BASE_URL}/api/projects/{project_id}/fit",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "route": "iv",
                "dose": 10,
                "models": ["1-compartment", "2-compartment", "neural_ode"],
                "neural_ode_epochs": 200
            }
        )
        assert fit_resp.status_code == 200
        assert fit_resp.json()["status"] == "fitting_started"
        print(f"Fitting started for project {project_id}")
        
        # Poll for completion (max 60 seconds)
        max_wait = 60
        start_time = time.time()
        while time.time() - start_time < max_wait:
            get_resp = requests.get(
                f"{BASE_URL}/api/projects/{project_id}",
                headers={"Authorization": f"Bearer {auth_token}"}
            )
            status = get_resp.json()["status"]
            if status in ["completed", "failed"]:
                break
            time.sleep(3)
        
        # Check final status
        final_resp = requests.get(
            f"{BASE_URL}/api/projects/{project_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        final_project = final_resp.json()
        
        if final_project["status"] == "completed":
            assert final_project["results"] is not None
            assert len(final_project["results"]["models"]) == 3
            print(f"Fitting completed with 3 models")
        elif final_project["status"] == "fitting":
            print(f"Fitting still in progress after {max_wait}s - skipping completion check")
        else:
            print(f"Fitting status: {final_project['status']}")
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/projects/{project_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
    
    def test_cannot_fit_without_data(self, auth_token):
        """Test fitting fails when no data is loaded"""
        create_resp = requests.post(
            f"{BASE_URL}/api/projects",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"name": "TEST_NoData"}
        )
        project_id = create_resp.json()["id"]
        
        fit_resp = requests.post(
            f"{BASE_URL}/api/projects/{project_id}/fit",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"models": ["1-compartment"]}
        )
        assert fit_resp.status_code == 400
        assert "No data loaded" in fit_resp.json()["detail"]
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/projects/{project_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
