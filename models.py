from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

# ==================== STUDENT MODEL ====================
# Add these models at the end of your models.py

class UserRole(models.Model):
    ROLE_CHOICES = [
        ('super_admin', 'Super Admin'),
        ('lab_admin', 'Lab Admin'),
        ('storekeeper', 'Storekeeper'),
        ('student', 'Student'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='role')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    assigned_lab = models.ForeignKey('Laboratory', on_delete=models.SET_NULL, null=True, blank=True, related_name='admins')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.role}"




class Student(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)

    def __str__(self):
        return self.name

# ==================== PROJECT MODEL ====================
class Project(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='projects')
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    created_at = models.DateField(auto_now_add=True, null=True, blank=True)
    
    def __str__(self):
        return self.name

# ==================== TEAM MEMBERS MODEL ====================
class TeamMembers(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='team_members') 
    name = models.CharField(max_length=100)
    email = models.EmailField()

    def __str__(self):
        return f"{self.name}"
    


# ==================== LABORATORY MODEL ====================
class Laboratory(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    location = models.CharField(max_length=200, blank=True)
    capacity = models.IntegerField(default=0)  # ADD THIS
    admin = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='managed_labs')  # ADD THIS
    description = models.TextField(blank=True)  # ADD THIS
    status = models.CharField(max_length=20, choices=[('active', 'Active'), ('inactive', 'Inactive')], default='active')  # ADD THIS
    created_at = models.DateTimeField(auto_now_add=True)  # ADD THIS
    updated_at = models.DateTimeField(auto_now=True)  # ADD THIS
    
    def __str__(self):
        return self.name
    
    @property
    def total_materials(self):
        return self.materials.count()
    
    @property
    def active_borrowings(self):
        return self.outputs.filter(status='borrowed').count()

# ==================== MATERIAL MODEL ====================
class Material(models.Model):
    STATUS_CHOICES = [
        ('available', 'Available'),
        ('low_stock', 'Low Stock'),
        ('out_of_stock', 'Out of Stock'),
    ]
    
    laboratory = models.ForeignKey('Laboratory', on_delete=models.CASCADE, related_name='materials', null=True, blank=True)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    quantity = models.IntegerField(default=0)
    unit = models.CharField(max_length=50, default='pieces')
    location = models.CharField(max_length=100, blank=True)
    category = models.CharField(max_length=100, blank=True)
    min_stock = models.IntegerField(default=0)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    qr_code = models.CharField(max_length=200, blank=True)  
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available')  
    created_at = models.DateTimeField(auto_now_add=True)  
    updated_at = models.DateTimeField(auto_now=True)  
    
    def __str__(self):
        return self.name
    
    @property
    def is_low_stock(self):
        """Check if material quantity is below minimum stock level"""
        if self.min_stock and self.min_stock > 0:
            return self.quantity <= self.min_stock
        return self.quantity <= 10  # Default threshold
    
    @property
    def status_display(self):
        """Get human-readable status"""
        status_map = {
            'available': 'Available',
            'low_stock': 'Low Stock',
            'out_of_stock': 'Out of Stock'
        }
        return status_map.get(self.status, 'Available')
    
    def save(self, *args, **kwargs):
        """Auto-update status based on quantity"""
        if self.quantity <= 0:
            self.status = 'out_of_stock'
        elif self.is_low_stock:
            self.status = 'low_stock'
        else:
            self.status = 'available'
        super().save(*args, **kwargs)


# ==================== MATERIAL OUTPUT MODEL ====================
class MaterialOutput(models.Model):
    STATUS_CHOICES = [
        ('borrowed', 'Borrowed'),
        ('returned', 'Returned'),
        ('overdue', 'Overdue'),
        ('transferred', 'Transferred'),
        ('lost', 'Lost'),
        ('damaged', 'Damaged'),
    ]
    
    CONDITION_CHOICES = [
        ('excellent', 'Excellent'),
        ('good', 'Good'),
        ('fair', 'Fair'),
        ('poor', 'Poor'),
        ('damaged', 'Damaged'),
    ]
    
    material = models.ForeignKey(Material, on_delete=models.CASCADE, related_name='outputs')
    quantity = models.IntegerField(default=1)
    laboratory = models.ForeignKey(Laboratory, on_delete=models.CASCADE, related_name='outputs')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, null=True, blank=True, related_name='borrowed_items')
    project = models.ForeignKey(Project, on_delete=models.CASCADE, null=True, blank=True, related_name='material_outputs')
    transferred_to = models.ForeignKey(Laboratory, on_delete=models.CASCADE, null=True, blank=True, related_name='received_outputs')
    issued_date = models.DateField(auto_now_add=True)
    expected_return_date = models.DateField()
    actual_return_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='borrowed')
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES, default='excellent')
    notes = models.TextField(blank=True)
    issued_by = models.CharField(max_length=100, blank=True)
    returned_to = models.CharField(max_length=100, blank=True)
    qr_code = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.material.name} - {self.student.name if self.student else 'Transfer'} - {self.status}"
    
    # FIXED: Removed the auto-override - status will stay as selected
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

# ==================== MATERIAL REQUEST MODEL ====================
class MaterialRequest(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='requests')
    material = models.ForeignKey(Material, on_delete=models.CASCADE, null=True, blank=True)
    items_count = models.IntegerField(default=1)
    quantity = models.IntegerField(default=1)
    created_at = models.DateField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateField(auto_now=True, null=True, blank=True)

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('completed', 'Completed'),
        ('rejected', 'Rejected'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    def __str__(self):
        return f"{self.project.name} - {self.items_count} items"
    





# Add these models to your existing models.py

class MaintenanceRecord(models.Model):
    MAINTENANCE_TYPES = [
        ('preventive', 'Preventive'),
        ('corrective', 'Corrective'),
        ('predictive', 'Predictive'),
        ('emergency', 'Emergency'),
    ]
    
    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('overdue', 'Overdue'),
    ]
    
    material = models.ForeignKey(Material, on_delete=models.CASCADE, related_name='maintenance_records')
    maintenance_type = models.CharField(max_length=20, choices=MAINTENANCE_TYPES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='scheduled')
    description = models.TextField(blank=True)
    last_maintenance_date = models.DateField(null=True, blank=True)
    next_maintenance_date = models.DateField()
    actual_completion_date = models.DateField(null=True, blank=True)
    cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    performed_by = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.material.name} - {self.maintenance_type} - {self.next_maintenance_date}"
    
    @property
    def is_overdue(self):
        return self.next_maintenance_date < timezone.now().date() and self.status != 'completed'

class MaintenanceAlert(models.Model):
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    material = models.ForeignKey(Material, on_delete=models.CASCADE, related_name='alerts')
    title = models.CharField(max_length=200)
    message = models.TextField()
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium')
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"{self.title} - {self.priority}"