from django.urls import path
from . import views

urlpatterns = [
    # Dashboard (existing)
    path('dashboard/', views.StudentDashboard, name='dashboard'),
    
    # Create Project (new)
    path('create-project/', views.create_project, name='create-project'),
    path('projects/', views.get_all_projects, name='all-projects'),
    path('projects/<int:project_id>/', views.get_project_details, name='project-details'),
    path('projects/<int:project_id>/update/', views.update_project, name='update-project'),
    path('projects/<int:project_id>/delete/', views.delete_project, name='delete-project'),
    
    # Team Members
    path('projects/<int:project_id>/add-member/', views.add_team_member, name='add-team-member'),
    path('projects/<int:project_id>/delete-member/<int:member_id>/', views.delete_team_member, name='delete-team-member'),
    
    # Materials
    path ('api/materials/', views.get_materials, name='materials'),
    path('api/laboratories/', views.laboratory_list, name='laboratories'),
    path('api/material-outputs/', views.material_output_list, name='material-outputs'),
    path('api/material-outputs/<int:output_id>/', views.material_output_detail, name='material-output-detail'),
    path('api/material-outputs/<int:output_id>/return/', views.return_material, name='return-material'),
    path('api/material-outputs/stats/', views.material_output_stats, name='material-output-stats'),
    
    # Students
    path('register/', views.register, name='register'),
    path('login/', views.login, name='login'),
    path('profile/', views.profile, name='profile'),
    path('logout/', views.logout, name='logout'),
    path('system-stats/', views.get_system_stats, name='system-stats'),


    # MAINTENANCE 


    path('maintenance/stats/', views.maintenance_stats, name='maintenance-stats'),
    path('maintenance/records/', views.maintenance_records, name='maintenance-records'),
    path('maintenance/records/<int:record_id>/', views.maintenance_record_detail, name='maintenance-record-detail'),
    path('maintenance/records/', views.maintenance_record_detail, name='maintenance-record-create'),
    path('maintenance/records/<int:record_id>/complete/', views.complete_maintenance, name='complete-maintenance'),
    path('maintenance/alerts/', views.maintenance_alerts, name='maintenance-alerts'),
    path('maintenance/alerts/<int:alert_id>/resolve/', views.resolve_alert, name='resolve-alert'),
    path('maintenance/materials-needing/', views.materials_needing_maintenance, name='materials-needing'),
    path('maintenance/schedule/', views.schedule_maintenance, name='schedule-maintenance'),





    # Add these to your urlpatterns

    # Super Admin URLs
    path('super-admin/stats/', views.super_admin_stats, name='super-admin-stats'),
    path('super-admin/laboratories/', views.get_all_laboratories, name='all-laboratories'),
    path('super-admin/laboratories/create/', views.create_laboratory, name='create-laboratory'),
    path('super-admin/laboratories/<int:lab_id>/update/', views.update_laboratory, name='update-laboratory'),
    path('super-admin/laboratories/<int:lab_id>/delete/', views.delete_laboratory, name='delete-laboratory'),
    path('super-admin/users/', views.get_all_users, name='all-users'),
    path('super-admin/users/<int:user_id>/delete/', views.delete_user, name='delete-user'),
    path('super-admin/users/<int:user_id>/role/', views.update_user_role, name='update-user-role'),
    path('super-admin/assign-lab-admin/', views.assign_lab_admin, name='assign-lab-admin'),
    path('super-admin/create-super-admin/', views.create_super_admin, name='create-super-admin'),
    
    
    
    # Storekeeper URLs
    path('storekeeper/stats/', views.storekeeper_stats, name='storekeeper-stats'),
    path('storekeeper/materials/', views.storekeeper_materials, name='storekeeper-materials'),
    path('storekeeper/materials/<int:material_id>/', views.storekeeper_material_detail, name='storekeeper-material-detail'),
    path('storekeeper/materials/create/', views.create_material, name='create-material'),
    path('storekeeper/materials/<int:material_id>/update/', views.update_material, name='update-material'),
    path('storekeeper/materials/<int:material_id>/delete/', views.delete_material, name='delete-material'),
    path('storekeeper/materials/<int:material_id>/qr-code/', views.generate_qr_code, name='generate-qr-code'),
    path('storekeeper/materials/<int:material_id>/adjust-stock/', views.adjust_stock, name='adjust-stock'),
    path('storekeeper/materials/<int:material_id>/maintenance/', views.add_to_maintenance, name='add-to-maintenance'),
    path('storekeeper/categories/', views.get_material_categories, name='material-categories'),
    path('storekeeper/low-stock/', views.low_stock_materials, name='low-stock-materials'),
    path('storekeeper/by-category/', views.materials_by_category, name='materials-by-category'),
    path('storekeeper/dashboard-summary/', views.storekeeper_dashboard_summary, name='storekeeper-dashboard-summary'),
    path('storekeeper/borrowings/', views.storekeeper_borrowings, name='storekeeper-borrowings'),
    path('storekeeper/inventory-summary/', views.inventory_summary, name='inventory-summary'),
]


