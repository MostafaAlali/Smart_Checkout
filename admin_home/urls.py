
from django.urls import path, include
from rest_framework.routers import SimpleRouter
from .views import EmployeeViewSet, ProductViewSet, BillFromAdminViewSet , BillFromAIViewSet ,CustomTokenObtainPairView ,LogoutView , AllBillsAPIView
from .views import get_streamlit_url
from rest_framework_simplejwt.views import  TokenRefreshView



router = SimpleRouter()
router.register('employees', EmployeeViewSet)
router.register('products', ProductViewSet)
router.register('bills/admin', BillFromAdminViewSet, basename='bill-admin')
router.register('bills/ai', BillFromAIViewSet, basename='bill-ai')

# urlpatterns = router.urls 
urlpatterns = [
    # JWT login & refresh
    path('api/login/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/logout/', LogoutView.as_view(), name='logout'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path("api/streamlit/", get_streamlit_url, name="streamlit-url"),
    path('bills/all/', AllBillsAPIView.as_view(), name='all-bills'),
    # Include router-generated URLs under /api/
    path('', include(router.urls)),
]