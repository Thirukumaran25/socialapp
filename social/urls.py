from django.urls import path
from django.contrib.auth.views import LogoutView
from .views import *

urlpatterns = [
    path('', home, name='home'),
    path('login/', login, name='login'),
    path('signup/', signup, name='signup'),
    path('logout/', LogoutView.as_view(), name='logout'),

    path('plan/', plan, name='plan'),
    path('billing/', billing_view, name='billing'),
    path('checkout/', checkout_view, name='checkout'),
    path('payment-success/', payment_success, name='payment_success'),

    path('search/', search_results, name='search_results'),
    path('search/suggestions/', search_suggestions, name='search_suggestions'),

    path('job/', job, name='job'),
    path('job/suggestions/', job_suggestions, name='job_suggestions'),
    path('post/<int:pk>/', post_detail_view, name='post_detail'),
    path('jobs/post/', post_job_view, name='post_job'),
    path("apply-job/<int:job_id>/", apply_job, name="apply_job"),
    path("save-job/<int:job_id>/", save_job, name="save_job"),
    path('job-detail/<int:job_id>/', job_detail_json, name='job_detail_json'),

    path("notifications/", notifications, name="notifications"),

    path('network/', network, name='network'),
    path('profile/', profile, name='profile'),
    path('profile/create/', profile, name='profile_create'),
    path('profile/<int:pk>/', profile, name='profile_view'), 
    
    path('message/send/<int:user_id>/', send_message_ajax, name='send_message_ajax'),
    path('inbox/', inbox_view, name='inbox'),
    path('inbox/<int:user_id>/', chat_detail_view, name='chat_detail'),
    
    path('create-post/', create_post_ajax, name='create_post_ajax'),
    path('delete-post/<int:post_id>/', delete_post_ajax, name='delete_post_ajax'),
    path('like/<int:post_id>/', toggle_like, name='toggle_like'),
    path('comment/<int:post_id>/', add_comment, name='add_comment'),
    path("insightful/<int:post_id>/", toggle_insightful, name="toggle_insightful"),
    path("share/<int:post_id>/", increase_share, name="increase_share"),

    path('profile/<int:pk>/update/', update_profile_ajax, name='profile_update_ajax'),
    path('profile/<int:pk>/save-experience/', save_experience_ajax, name='save_experience_ajax'),
    path('profile/<int:pk>/add-experience/', add_experience_ajax, name='add_experience_ajax'),
    path('profile/<int:pk>/delete-experience/', delete_experience_ajax, name='delete_experience_ajax'),
    path('profile/<int:pk>/delete-skill/', delete_skill_ajax, name='delete_skill_ajax'),
    path('profile/<int:pk>/add-skill/', add_skill_ajax, name='add_skill_ajax'),
    path('profile/<int:pk>/connect/', toggle_connection_ajax, name='toggle_connection'),
]