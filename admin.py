from django.contrib import admin

from .models import Student, Project, TeamMembers, Material, MaterialRequest , Laboratory, MaterialOutput , MaintenanceRecord, MaintenanceAlert , UserRole 

admin.site.register(Student)
admin.site.register(Project)    
admin.site.register(TeamMembers)
admin.site.register(Material)
admin.site.register(MaterialRequest)
admin.site.register(Laboratory)
admin.site.register(MaterialOutput)
admin.site.register(MaintenanceRecord)
admin.site.register(MaintenanceAlert)
admin.site.register(UserRole)




# Register your models here.
