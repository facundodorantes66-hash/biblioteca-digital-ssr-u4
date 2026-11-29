from fastapi import FastAPI, Request, Form
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from database import get_connection

app = FastAPI()
templates = Jinja2Templates(directory="templates")


@app.get("/")
def inicio(request: Request):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT * FROM libros ORDER BY id DESC")
    libros = cur.fetchall()

    cur.execute("SELECT * FROM usuarios ORDER BY id DESC")
    usuarios = cur.fetchall()

    cur.execute("""
        SELECT p.id, p.fecha_prestamo, p.estado, p.libro_id,
               l.titulo AS libro, u.nombre AS usuario
        FROM prestamos p
        JOIN libros l ON p.libro_id = l.id
        JOIN usuarios u ON p.usuario_id = u.id
        ORDER BY p.id DESC
    """)
    prestamos = cur.fetchall()

    cur.close()
    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "libros": libros,
            "usuarios": usuarios,
            "prestamos": prestamos,
        },
    )


@app.post("/libros/crear")
def crear_libro(
    titulo: str = Form(...),
    autor: str = Form(...),
    categoria: str = Form(...),
    stock: int = Form(...),
):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO libros (titulo, autor, categoria, stock) VALUES (%s, %s, %s, %s)",
        (titulo.strip(), autor.strip(), categoria.strip(), stock),
    )
    conn.commit()
    cur.close()
    conn.close()
    return RedirectResponse(url="/", status_code=303)


@app.get("/libros/editar/{libro_id}")
def editar_libro_vista(request: Request, libro_id: int):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM libros WHERE id = %s", (libro_id,))
    libro = cur.fetchone()
    cur.close()
    conn.close()
    return templates.TemplateResponse(
        request=request,
        name="edit_book.html",
        context={"libro": libro},
    )


@app.post("/libros/editar/{libro_id}")
def actualizar_libro(
    libro_id: int,
    titulo: str = Form(...),
    autor: str = Form(...),
    categoria: str = Form(...),
    stock: int = Form(...),
):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE libros
        SET titulo = %s, autor = %s, categoria = %s, stock = %s
        WHERE id = %s
        """,
        (titulo.strip(), autor.strip(), categoria.strip(), stock, libro_id),
    )
    conn.commit()
    cur.close()
    conn.close()
    return RedirectResponse(url="/", status_code=303)


@app.post("/libros/eliminar/{libro_id}")
def eliminar_libro(libro_id: int):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM libros WHERE id = %s", (libro_id,))
    conn.commit()
    cur.close()
    conn.close()
    return RedirectResponse(url="/", status_code=303)


@app.post("/usuarios/crear")
def crear_usuario(nombre: str = Form(...), correo: str = Form(...)):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO usuarios (nombre, correo) VALUES (%s, %s) ON CONFLICT (correo) DO NOTHING",
        (nombre.strip(), correo.strip()),
    )
    conn.commit()
    cur.close()
    conn.close()
    return RedirectResponse(url="/", status_code=303)


@app.post("/prestamos/crear")
def crear_prestamo(libro_id: int = Form(...), usuario_id: int = Form(...)):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT stock FROM libros WHERE id = %s", (libro_id,))
    libro = cur.fetchone()

    if libro and libro["stock"] > 0:
        cur.execute(
            "INSERT INTO prestamos (libro_id, usuario_id, estado) VALUES (%s, %s, 'Prestado')",
            (libro_id, usuario_id),
        )
        cur.execute(
            "UPDATE libros SET stock = stock - 1 WHERE id = %s",
            (libro_id,),
        )
        conn.commit()

    cur.close()
    conn.close()
    return RedirectResponse(url="/", status_code=303)


@app.post("/prestamos/devolver/{prestamo_id}")
def devolver_prestamo(prestamo_id: int):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT libro_id, estado FROM prestamos WHERE id = %s", (prestamo_id,))
    prestamo = cur.fetchone()

    if prestamo and prestamo["estado"] == "Prestado":
        cur.execute(
            "UPDATE prestamos SET estado = 'Devuelto' WHERE id = %s",
            (prestamo_id,),
        )
        cur.execute(
            "UPDATE libros SET stock = stock + 1 WHERE id = %s",
            (prestamo["libro_id"],),
        )
        conn.commit()

    cur.close()
    conn.close()
    return RedirectResponse(url="/", status_code=303)