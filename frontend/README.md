# واجهة React

تشغيل للتطوير (شغّل الـ API على 8000 الأول):

    cd frontend
    npm install
    npm run dev        # http://localhost:5173

تشغيل نهائي (الـ API نفسه يخدم الواجهة على 8000):

    cd frontend
    npm install
    npm run build
    cd ..
    uvicorn api:app --port 8000    # http://localhost:8000

لو مجلد `frontend/dist` غير موجود، الـ API يشتغل زي الأول بدون أي تغيير.
