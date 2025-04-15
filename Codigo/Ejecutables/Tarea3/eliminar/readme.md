Se agregan países corriendo en terminal, luego de haberlo ejecutado:

curl -X POST http://127.0.0.1:5000/paises \
-H "Content-Type: application/json" \
-d '{"id":4, "alpha2":"af", "alpha3":"afg", "name":"Afghanistan"}'
{
  "alpha2": "af",
  "alpha3": "afg",
  "id": 4,
  "name": "Afghanistan"
}


