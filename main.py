import json
import random,string
class Bank:
    database="data.json"
    data=[] #dummy data

    with open ("data.json","r") as fs:
        data=json.loads(fs.read())


    @classmethod
    def __update(cls):
         with open("data.json","w") as fs:
            fs.write(json.dumps(cls.data))

    def __generate_account():
        digit=random.choices(string.digits,k=3)
        alpha=random.choices(string.ascii_letters,k=2)
        special=random.choices("!@#$%^&*_",k=1)
        all=digit+special+alpha
        random.shuffle(all)
        return "".join(all)

    def CreateAccount(self):
        info={
            "name" :input("enter your name:->"),
            "age" :int(input("enter your age:->")),
            "phone":int(input("enter your contact no.")),
            "email":input("enter your email id:->"),
            "pin":int(input("enter your pin:->")),
            "accountno.":Bank.__generate_account(),
            "balance":0
        }
        if info["age"]<18 or len(str(info["pin"]))!=4:
            print("account not created ")
        else:
            print("bank account created ")
            for key,value in info.items():
                    print(f"{key}:{value}")
            Bank.data.append(info)
            Bank.__update()

    def DepositMoney(self):
        accountno = input("enter your account number:->")
        pin= int(input("enter your pin:->"))
        user=[i for i in Bank.data if i["accountno."]== accountno and i["pin"]==pin] #list comprehension

        if user== False:
            print ("user does not exists....")

        else:
            amount= int(input("enter amount to deposit:->"))
            if amount> 10000 or amount<0:
                print("sorry ! amount is too much to deposit")
            else:
                user[0]["balance"] +=amount
                Bank.__update()
                print("amount deposited successfully ")


    def WithdrawMoney(self):
        accountno = input("enter your account number:->")
        pin= int(input("enter your pin:->"))

        user=[i for i in Bank.data if i["accountno."]== accountno and i["pin"]==pin]

        if user== False:
            print ("user does not exists....")

        else:
            amount= int(input("enter amount to withdraw:->"))
            if user[0]["balance"] < amount:
                print("sorry ! amount is too much to deposit")
            else:
                user[0]["balance"] -=amount
                Bank.__update()
                print("amount withdrawn successfully ")

    def Showdetails(self):
        accountno= input("enter your account number:->")
        pin= int(input("enter your  pin:->"))
        user=[]
        for i in Bank.data:
            if i["accountno."] == accountno and i["pin"]== pin:
                user.append(i)
        else:
            for key, value in user[0].items():
                print(f"{key}:{value}")

        if user ==False:
            print("no such user exists")
        

    def Deleteuser(self):
        accountno= input("enter your account number:->")
        pin= int(input("enter your  pin:->"))
        user=[]
        for i in Bank.data:
            if i["accountno."] == accountno and i["pin"]== pin:
                user.append(i)

        if user==[]:
            print("no such user exists... ")

        else:
            check= input("do you really want to delete your account?(y/n)")
            if check == "n" or check == "N" :
                print("bypasssed")

            else:
                Bank.data.remove(user[0])
                print("user deleted successfully ")
                Bank.__update()

    def UpdateDetails(self):
        accountno= input("enter your account number:->")
        pin= int(input("enter your  pin:->"))
        user=[]
        for i in Bank.data:
            if i["accountno."] == accountno and i["pin"]== pin:
                user.append(i)

        if user==False:
            print("no such user exists... ")

        else:
            print("you cannot change your balance and account number \n fill  the details for change or leave it empty if no change")

            new_info={
                "name":input("enter your new name:->"),
                "age":input("enter your age:->"),
                "email":input("enter your updated email:->"),
                "pin":input("enter your UPATED pin:->"),
                "phone":input("enter Your updated contact number:->")
            }
            if new_info["name"]=="":
                new_info["name"]=user[0]["name"]

            if new_info["age"]=="":
                new_info["age"]=user[0]["age"]

            if new_info["email"]=="":
                new_info["email"]=user[0]["email"]

            if new_info["pin"]=="":
                new_info["pin"]=user[0]["pin"]

            if new_info["phone"]=="":
                new_info["phone"]=user[0]["phone"]

            new_info["accountno."]= user[0]["accountno."]
            new_info["balance"]= user[0]["balance"] 
            if type(new_info["age"])==str:
                new_info["age"]=int(new_info["age"])

            if type(new_info["pin"])==str:
                new_info["pin"]=int(new_info["pin"])

            if type(new_info["phoneno"])==str:
                new_info["phoneno"]=int(new_info["phoneno"])

            for  i in new_info:
                if new_info[i]==user[0][i]:
                    continue
                else:
                    user[0][i]=new_info[i]

            Bank.__update()
            print("details updated successfully ")

user=Bank()

print("press 1. for creating new bank account")
print("press 2 for depositing  amount in bank")
print("press 3 for withdrawing ")
print("press 4 for show detail")
print("press 5 for update details  ")
print("press 6 for deleting any user ")


choice=int(input("enter your choice:->"))
if choice==1:
    user.CreateAccount()
    print(user.data)
elif choice==2:
    user.DepositMoney()
elif choice ==3:
    user.WithdrawMoney()
elif choice==4:
    user.Showdetails()
elif choice==5:
    user.UpdateDetails()
elif choice ==6:
    user.Deleteuser()






