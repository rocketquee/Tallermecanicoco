with open('frontend/src/App.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

old = (
    "              <Route element={<RutaPorRol roles={['Administrador']} />}>\n"
    "                <Route path=\"/pagos\" element={<Pagos />} />\n"
    "                <Route path=\"/configuracion\" element={<Configuracion />} />\n"
    "              </Route>"
)

new = (
    "              <Route element={<RutaPorRol roles={['Administrador']} />}>\n"
    "                <Route path=\"/pagos\" element={<Pagos />} />\n"
    "                <Route path=\"/configuracion\" element={<Configuracion />} />\n"
    "                <Route path=\"/dashboard/premium\" element={<DashboardPremium />} />\n"
    "                <Route path=\"/dashboard/ficha360/:tipo/:id\" element={<Ficha360 />} />\n"
    "                <Route path=\"/dashboard/autos-cortesia\" element={<AutosCortesia />} />\n"
    "                <Route path=\"/dashboard/recordatorios\" element={<Recordatorios />} />\n"
    "                <Route path=\"/reportes\" element={<Reportes />} />\n"
    "              </Route>"
)

content = content.replace(old, new)
with open('frontend/src/App.tsx', 'w', encoding='utf-8') as f:
    f.write(content)
print('Routes added')