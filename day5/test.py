# ENCAPSULATION 


# class Hello:
     
#     def __init__(self):
#         self.a=10
#     def hii(self):
#         print("Hii there")
#     def namaste(self):
#         print("Namaste")
#     def num(self):
#         sum=self.a
#         print(sum)

# helloworld =Hello() 
# helloworld.namaste()    
# helloworld.hii() 
# helloworld.num()     




#INHERITANCE



class students:
    def piyush(self):
        print("hey piyush")
    


class teacher(students):
    def vineet(self):
        print(" hello ")



t=teacher()

t.piyush()





# POLYMORPHISM


class piyush:
    def voice(self):
        print("pyari")


class sapna:
    def voice(self):
        print("chilana")


class dichiyaa:
    def voice(self):
        print("bahut pyari")


d=dichiyaa()
p=piyush()
s=sapna()


d.voice()
p.voice()
s.voice()



# 